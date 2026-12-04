from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from uuid import uuid4

import networkx as nx


PREFERENCES = {"shortest", "stairs", "elevator", "step_free"}
WALKING_SPEED_MPS = 1.25
STAIR_SPEED_MPS = 0.72
ELEVATOR_WAIT_SECONDS = 12
ELEVATOR_SECONDS_PER_FLOOR = 4


class InvalidLocationError(ValueError):
    pass


class RouteUnavailableError(RuntimeError):
    pass


def _edge_weight(edge: dict[str, Any], preference: str, risk_factor: float) -> float:
    weight = float(edge["default_cost"])
    if preference == "elevator" and edge["connection_type"] == "stair-transition":
        weight += 12.0
    if preference == "elevator" and edge["connection_type"] == "elevator-transition":
        weight *= 0.15
    return weight + max(0.0, float(edge.get("risk_score", 0.0))) * risk_factor


def _usable_graph(graph: nx.Graph, preference: str, blocked_nodes: Iterable[str] = (),
                  blocked_edges: Iterable[tuple[str, str]] = (), risk_factor: float = 0.0) -> nx.Graph:
    usable = nx.Graph()
    blocked_node_set = set(blocked_nodes)
    blocked_edge_set = {frozenset(edge) for edge in blocked_edges}
    for node_id, data in graph.nodes(data=True):
        if data.get("enabled", True) and not data.get("blocked", False) and node_id not in blocked_node_set:
            usable.add_node(node_id, **data)
    for source, destination, data in graph.edges(data=True):
        if source not in usable or destination not in usable:
            continue
        if not data.get("enabled", True) or data.get("blocked", False) or frozenset((source, destination)) in blocked_edge_set:
            continue
        kind = data["connection_type"]
        if preference == "stairs" and kind == "elevator-transition":
            continue
        if preference == "step_free" and not data["accessibility"].get("step_free", False):
            continue
        if preference == "elevator" and kind == "stair-transition":
            data = {**data, "default_cost": float(data["default_cost"]) + 12.0}
        elif preference == "elevator" and kind == "elevator-transition":
            data = {**data, "default_cost": float(data["default_cost"]) * 0.15}
        usable.add_edge(source, destination, **data, weight=_edge_weight(data, "shortest", risk_factor))
    return usable


def _oriented_edge_path(graph: nx.Graph, source: str, destination: str, edge: dict[str, Any]) -> list[dict[str, float]]:
    points = list(edge["path"])
    start = graph.nodes[source]["coordinates"]
    end = graph.nodes[destination]["coordinates"]
    if edge["connection_type"] == "stair-transition":
        if points and points[0]["y"] > points[-1]["y"]:
            points.reverse()
        if start["y"] > end["y"]:
            points.reverse()
        points[0], points[-1] = start, end
        return points
    return [start, end]


def _instruction(edge_type: str, source: dict[str, Any], destination: dict[str, Any]) -> str:
    floor = source["floor_id"].replace("floor-", "Floor ")
    if edge_type == "classroom-access":
        if source["node_type"] == "classroom":
            return f"Leave {source['label']} through its classroom door."
        return f"Enter {destination['label']} from the doorway."
    if edge_type == "doorway":
        if source["node_type"] == "classroom-door":
            return f"Pass through the open doorway into the corridor on {floor}."
        return f"Pass through the open doorway into {destination['label'].replace('Door ', 'Room ')}."
    if edge_type in {"corridor", "corridor-connector", "staircase-approach", "elevator-approach", "restroom-approach"}:
        return f"Follow the main corridor on {floor}." if edge_type in {"corridor", "corridor-connector"} else f"Continue through the end vestibule on {floor}."
    if edge_type == "staircase-access":
        return f"Enter {source['label']}."
    if edge_type == "stair-transition":
        return f"Take {source['label']} from {floor} to {destination['floor_id'].replace('floor-', 'Floor ')}."
    if edge_type == "elevator-transition":
        return f"Take the Central Elevator from {floor} to {destination['floor_id'].replace('floor-', 'Floor ')}."
    if edge_type == "emergency-exit-access":
        if source["node_type"] == "emergency-exit":
            return f"Enter the building from {source['label']}."
        return f"Continue to {destination['label']} and exit the building."
    if destination["node_type"] == "classroom-door":
        return f"Continue to the door for {destination['label'].replace('Door ', 'Room ')}."
    if source["node_type"] == "classroom-door" and destination["node_type"] == "corridor-intersection":
        return f"Pass through the open doorway from {source['label']} to the corridor."
    if destination["node_type"] == "restroom-entrance":
        return f"Arrive at {destination['label']}."
    if destination["node_type"] == "emergency-exit":
        return f"Continue to {destination['label']}."
    if destination["node_type"] == "classroom":
        return f"Enter {destination['label']}."
    return f"Continue toward {destination['label']} on {floor}."


def _compose_steps(graph: nx.Graph, segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Turn graph edges into concise instructions while retaining segment references."""
    steps: list[dict[str, Any]] = []
    index = 0
    while index < len(segments):
        segment = segments[index]
        start_node = graph.nodes[segment["fromNodeId"]]
        end_node = graph.nodes[segment["toNodeId"]]
        kind = segment["connectionType"]
        grouped_indices = [index]
        instruction = _instruction(kind, start_node, end_node)

        if kind == "classroom-access" and start_node["node_type"] == "classroom" and index + 1 < len(segments) and segments[index + 1]["connectionType"] == "doorway":
            grouped_indices.append(index + 1)
            instruction = f"Leave {start_node['label']} through its open classroom door."
        elif kind == "doorway" and end_node["node_type"] == "classroom-door" and index + 1 < len(segments) and segments[index + 1]["connectionType"] == "classroom-access":
            grouped_indices.append(index + 1)
            destination_node = graph.nodes[segments[index + 1]["toNodeId"]]
            instruction = f"Enter {destination_node['label']} through its classroom door."
        elif kind in {"corridor", "corridor-connector", "staircase-approach", "staircase-access"}:
            while index + 1 < len(segments) and segments[index + 1]["connectionType"] in {"corridor", "corridor-connector", "staircase-approach", "staircase-access"}:
                index += 1
                grouped_indices.append(index)
            last_node = graph.nodes[segments[grouped_indices[-1]]["toNodeId"]]
            floor_label = start_node["floor_id"].replace("floor-", "Floor ")
            if last_node["node_type"] == "staircase-landing":
                instruction = f"Follow the main corridor on {floor_label} to {last_node['label']}."
            else:
                delta_x = last_node["coordinates"]["x"] - start_node["coordinates"]["x"]
                direction = "east" if delta_x > 0.2 else "west" if delta_x < -0.2 else "to the nearby connection"
                instruction = f"Follow the main corridor {direction} on {floor_label}."

        group_end = graph.nodes[segments[grouped_indices[-1]]["toNodeId"]]
        distance = round(sum(segments[item]["distanceM"] for item in grouped_indices), 2)
        steps.append({
            "index": len(steps),
            "instruction": instruction,
            "floorId": start_node["floor_id"],
            "fromNodeId": segment["fromNodeId"],
            "toNodeId": segments[grouped_indices[-1]]["toNodeId"],
            "toFloorId": group_end["floor_id"],
            "elementId": segment.get("elementId") or segments[grouped_indices[-1]].get("elementId"),
            "connectionType": kind,
            "distanceM": distance,
            "segmentIndex": grouped_indices[0],
            "segmentIndices": grouped_indices,
        })
        index = grouped_indices[-1] + 1
    return steps


def calculate_route(graph: nx.Graph, source: str, destination: str, preference: str = "shortest",
                    blocked_nodes: Iterable[str] = (), blocked_edges: Iterable[tuple[str, str]] = (),
                    risk_factor: float = 0.0) -> dict[str, Any]:
    if preference not in PREFERENCES:
        raise ValueError(f"Unsupported routing preference: {preference}")
    for location in (source, destination):
        if location not in graph:
            raise InvalidLocationError(f"Unknown navigation location: {location}")

    if source == destination:
        node = graph.nodes[source]
        floor_name = node["floor_id"].replace("floor-", "Floor ")
        return {
            "available": True, "routeId": str(uuid4()), "source": node["label"], "destination": node["label"],
            "sourceId": source, "destinationId": destination, "preference": preference,
            "nodes": [{"id": source, **node}], "coordinates": [node["coordinates"]], "segments": [],
            "floorTransitions": [], "floorsInvolved": [node["floor_id"]], "totalDistanceM": 0.0,
            "totalWalkingDistanceM": 0.0, "estimatedTravelTimeSeconds": 0,
            "connectionsUsed": [], "steps": [{"index": 0, "instruction": f"You are already at {node['label']} on {floor_name}.", "floorId": node["floor_id"], "fromNodeId": source, "toNodeId": destination, "connectionType": "arrival", "distanceM": 0.0}],
        }

    usable = _usable_graph(graph, preference, blocked_nodes, blocked_edges, risk_factor)
    for _, _, data in usable.edges(data=True):
        data["weight"] = _edge_weight(data, "shortest", risk_factor)
    try:
        path = nx.shortest_path(usable, source, destination, weight="weight", method="dijkstra")
    except (nx.NetworkXNoPath, nx.NodeNotFound) as error:
        raise RouteUnavailableError(f"No {preference.replace('_', ' ')} route is available between those locations.") from error

    route_nodes = [{"id": node_id, **graph.nodes[node_id]} for node_id in path]
    route_edges: list[dict[str, Any]] = []
    total_distance = 0.0
    walking_distance = 0.0
    travel_seconds = 0.0
    transitions: list[dict[str, Any]] = []
    connections: list[str] = []
    floors: list[str] = []

    for node in route_nodes:
        if node["floor_id"] not in floors:
            floors.append(node["floor_id"])

    for index, (left, right) in enumerate(zip(path, path[1:])):
        edge = graph.edges[left, right]
        start_node, end_node = graph.nodes[left], graph.nodes[right]
        connection_type = edge["connection_type"]
        path_coordinates = _oriented_edge_path(graph, left, right, edge)
        distance_m = float(edge["distance_m"])
        walk_m = float(edge["walking_distance_m"])
        total_distance += distance_m
        walking_distance += walk_m
        if connection_type == "stair-transition":
            travel_seconds += distance_m / STAIR_SPEED_MPS
            transitions.append({"fromFloor": start_node["floor_id"], "toFloor": end_node["floor_id"], "connectionType": "stairs", "elementId": start_node["associated_element_id"], "name": start_node["label"]})
        elif connection_type == "elevator-transition":
            floors_apart = abs(int(start_node["floor_id"].split("-")[-1]) - int(end_node["floor_id"].split("-")[-1]))
            travel_seconds += ELEVATOR_WAIT_SECONDS + ELEVATOR_SECONDS_PER_FLOOR * floors_apart
            transitions.append({"fromFloor": start_node["floor_id"], "toFloor": end_node["floor_id"], "connectionType": "elevator", "elementId": start_node["associated_element_id"], "name": "Central Elevator"})
        elif connection_type == "classroom-access":
            travel_seconds += distance_m / WALKING_SPEED_MPS
        else:
            travel_seconds += walk_m / WALKING_SPEED_MPS
        if connection_type not in connections:
            connections.append(connection_type)

        segment = {
            "index": index, "fromNodeId": left, "toNodeId": right, "connectionType": connection_type,
            "floorId": start_node["floor_id"] if start_node["floor_id"] == end_node["floor_id"] else None,
            "fromFloorId": start_node["floor_id"], "toFloorId": end_node["floor_id"],
            "elementId": start_node.get("associated_element_id") if connection_type in {"stair-transition", "elevator-transition"} else None,
            "distanceM": round(distance_m, 2), "walkingDistanceM": round(walk_m, 2), "coordinates": path_coordinates,
        }
        route_edges.append(segment)
    steps = _compose_steps(graph, route_edges)

    return {
        "available": True,
        "routeId": str(uuid4()),
        "source": graph.nodes[source]["label"],
        "destination": graph.nodes[destination]["label"],
        "sourceId": source,
        "destinationId": destination,
        "preference": preference,
        "nodes": route_nodes,
        "coordinates": [node["coordinates"] for node in route_nodes],
        "segments": route_edges,
        "floorTransitions": transitions,
        "floorsInvolved": floors,
        "totalDistanceM": round(total_distance, 2),
        "totalWalkingDistanceM": round(walking_distance, 2),
        "estimatedTravelTimeSeconds": round(travel_seconds),
        "connectionsUsed": connections,
        "steps": steps,
    }
