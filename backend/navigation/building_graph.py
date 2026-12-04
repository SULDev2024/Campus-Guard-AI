from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import networkx as nx


BUILDING_JSON = Path(__file__).resolve().parents[2] / "frontend" / "src" / "data" / "building.json"


def load_building_data(path: Path = BUILDING_JSON) -> dict[str, Any]:
    """Load the frontend's canonical building geometry instead of duplicating it."""
    return json.loads(path.read_text(encoding="utf-8"))


def _point(x: float, z: float, elevation: float, offset: float = 0.18) -> dict[str, float]:
    return {"x": round(x, 3), "y": round(elevation + offset, 3), "z": round(z, 3)}


def _distance(a: dict[str, float], b: dict[str, float]) -> float:
    return round(math.dist((a["x"], a["y"], a["z"]), (b["x"], b["y"], b["z"])), 3)


def _add_node(graph: nx.Graph, node_id: str, floor_id: str, coordinates: dict[str, float], node_type: str,
              associated_element_id: str | None = None, label: str | None = None) -> None:
    graph.add_node(
        node_id,
        id=node_id,
        floor_id=floor_id,
        coordinates=coordinates,
        node_type=node_type,
        associated_element_id=associated_element_id,
        label=label or node_id,
        enabled=True,
        blocked=False,
    )


def _add_edge(graph: nx.Graph, source: str, destination: str, connection_type: str,
              accessibility: dict[str, bool], path: list[dict[str, float]] | None = None,
              distance: float | None = None, walking_distance: float | None = None) -> None:
    start = graph.nodes[source]["coordinates"]
    end = graph.nodes[destination]["coordinates"]
    path_points = path or [start, end]
    edge_distance = distance if distance is not None else sum(_distance(a, b) for a, b in zip(path_points, path_points[1:]))
    walking_distance_m = walking_distance if walking_distance is not None else edge_distance
    graph.add_edge(
        source,
        destination,
        distance_m=round(edge_distance, 3),
        walking_distance_m=round(walking_distance_m, 3),
        connection_type=connection_type,
        accessibility=accessibility,
        default_cost=round(edge_distance, 3),
        enabled=True,
        blocked=False,
        risk_score=0.0,
        path=path_points,
    )


def _stair_path(stair: dict[str, Any], lower_elevation: float, floor_height: float) -> list[dict[str, float]]:
    """Approximate the two switchback flights visible in the Three.js stair core."""
    x, z = stair["position"]["x"], stair["position"]["z"]
    points = [_point(x, z - 1.4, lower_elevation)]
    for step in range(6):
        offset = -1.15 + step * 0.22
        points.append(_point(x - 0.78, z + offset, lower_elevation + (step + 1) * 0.29))
    points.append(_point(x, z, lower_elevation + 2.0))  # mid-landing
    for step in range(6):
        offset = -1.15 + step * 0.22
        points.append(_point(x + 0.78, z - offset, lower_elevation + 2.05 + (step + 1) * 0.29))
    points.append(_point(x, z, lower_elevation + floor_height))
    return points


def build_navigation_graph(building: dict[str, Any]) -> nx.Graph:
    """Build walkable topology from existing rooms, corridor, cores, restrooms and exits."""
    graph = nx.Graph(building_id=building["buildingId"], units="meters")
    floors = sorted(building["floors"], key=lambda item: item["level"])
    floor_by_id = {floor["id"]: floor for floor in floors}
    floor_height = building["dimensions"]["floorHeight"]

    for floor in floors:
        floor_id, elevation = floor["id"], floor["elevation"]
        corridor = floor["corridor"]
        corridor_z = corridor["z"] + corridor["depth"] / 2
        x_positions = {round(corridor["x"], 3), round(corridor["x"] + corridor["width"], 3)}
        x_positions.add(round(building["elevator"]["position"]["x"], 3))

        for room in floor["rooms"]:
            x_positions.add(round(room["position"]["x"], 3))
            center = _point(room["position"]["x"], room["position"]["z"], elevation)
            is_north = room["door"]["wall"] == "north"
            threshold_z = corridor["z"] + corridor["depth"] if is_north else corridor["z"]
            hallway_z = threshold_z - 0.2 if is_north else threshold_z + 0.2
            door_id = f"{room['id']}-door"
            branch_id = f"{room['id']}-corridor-node"
            _add_node(graph, room["id"], floor_id, center, "classroom", room["id"], f"Room {room['number']}")
            _add_node(graph, door_id, floor_id, _point(room["position"]["x"], threshold_z, elevation), "classroom-door", room["id"], f"Door {room['number']}")
            _add_node(graph, branch_id, floor_id, _point(room["position"]["x"], hallway_z, elevation), "corridor-intersection", room["id"], f"Corridor outside {room['number']}")
            _add_edge(graph, room["id"], door_id, "classroom-access", {"step_free": True, "wheelchair_accessible": True})
            _add_edge(graph, door_id, branch_id, "doorway", {"step_free": True, "wheelchair_accessible": True})

        spine_ids: dict[float, str] = {}
        for x in sorted(x_positions):
            spine_id = f"{floor_id}-corridor-{x:g}"
            spine_ids[x] = spine_id
            _add_node(graph, spine_id, floor_id, _point(x, corridor_z, elevation), "corridor-intersection", corridor["id"], f"{floor['name']} corridor")

        for room in floor["rooms"]:
            is_north = room["door"]["wall"] == "north"
            threshold_z = corridor["z"] + corridor["depth"] if is_north else corridor["z"]
            hallway_z = threshold_z - 0.2 if is_north else threshold_z + 0.2
            branch_id = f"{room['id']}-corridor-node"
            spine_id = spine_ids[round(room["position"]["x"], 3)]
            _add_edge(graph, branch_id, spine_id, "corridor-connector", {"step_free": True, "wheelchair_accessible": True})

        ordered_spine = [spine_ids[x] for x in sorted(spine_ids)]
        for left, right in zip(ordered_spine, ordered_spine[1:]):
            _add_edge(graph, left, right, "corridor", {"step_free": True, "wheelchair_accessible": True})

        west_corridor = spine_ids[round(corridor["x"], 3)]
        east_corridor = spine_ids[round(corridor["x"] + corridor["width"], 3)]

        for stair in building["stairs"]:
            at_west = stair["position"]["x"] < corridor["x"]
            entry_x = corridor["x"] - 0.6 if at_west else corridor["x"] + corridor["width"] + 0.6
            corridor_node = west_corridor if at_west else east_corridor
            entry_id = f"{stair['id']}-{floor_id}-entrance"
            landing_id = f"{stair['id']}-{floor_id}-landing"
            _add_node(graph, entry_id, floor_id, _point(entry_x, corridor_z, elevation), "staircase-entrance", stair["id"], stair["name"])
            _add_node(graph, landing_id, floor_id, _point(stair["position"]["x"], stair["position"]["z"], elevation), "staircase-landing", stair["id"], stair["name"])
            _add_edge(graph, corridor_node, entry_id, "staircase-approach", {"step_free": True, "wheelchair_accessible": True})
            _add_edge(graph, entry_id, landing_id, "staircase-access", {"step_free": True, "wheelchair_accessible": True})

        lift = building["elevator"]
        lift_entry_id = f"{lift['id']}-{floor_id}-entrance"
        _add_node(graph, lift_entry_id, floor_id, _point(lift["position"]["x"], lift["position"]["z"] - lift["dimensions"]["depth"] / 2, elevation), "elevator-entrance", lift["id"], lift["name"])
        _add_edge(graph, spine_ids[round(lift["position"]["x"], 3)], lift_entry_id, "elevator-approach", {"step_free": True, "wheelchair_accessible": True})

    # The room ends and restroom vestibules share the open end zones beside each stair core.
    for restroom in building["restrooms"]:
        for floor in floors:
            entrance_id = f"{restroom['id']}-{floor['id']}-entrance"
            side = "west" if restroom["position"]["x"] < building["dimensions"]["width"] / 2 else "east"
            edge_x = floor["corridor"]["x"] if side == "west" else floor["corridor"]["x"] + floor["corridor"]["width"]
            corridor_z = floor["corridor"]["z"] + floor["corridor"]["depth"] / 2
            _add_node(graph, entrance_id, floor["id"], _point(restroom["position"]["x"], restroom["position"]["z"], floor["elevation"]), "restroom-entrance", restroom["id"], restroom["name"])
            _add_edge(graph, f"{floor['id']}-corridor-{edge_x:g}", entrance_id, "restroom-approach", {"step_free": True, "wheelchair_accessible": True})

    for exit_item in building["emergencyExits"]:
        floor = floor_by_id[exit_item["floorId"]]
        west_side = exit_item["direction"] == "west"
        stair = next(item for item in building["stairs"] if (item["position"]["x"] < building["dimensions"]["width"] / 2) == west_side)
        landing_id = f"{stair['id']}-{floor['id']}-landing"
        exit_id = exit_item["id"]
        _add_node(graph, exit_id, floor["id"], _point(exit_item["position"]["x"], exit_item["position"]["z"], floor["elevation"]), "emergency-exit", exit_id, exit_item["name"])
        _add_edge(graph, landing_id, exit_id, "emergency-exit-access", {"step_free": True, "wheelchair_accessible": True})

    # Connect vertically adjacent floors, preserving stair and elevator element IDs.
    for stair in building["stairs"]:
        connected = [floor_by_id[floor_id] for floor_id in stair["connectsFloors"]]
        connected.sort(key=lambda item: item["level"])
        for lower, upper in zip(connected, connected[1:]):
            lower_id = f"{stair['id']}-{lower['id']}-landing"
            upper_id = f"{stair['id']}-{upper['id']}-landing"
            path = _stair_path(stair, lower["elevation"], floor_height)
            _add_edge(graph, lower_id, upper_id, "stair-transition", {"step_free": False, "wheelchair_accessible": False}, path=path)

    lift = building["elevator"]
    connected = [floor_by_id[floor_id] for floor_id in lift["connectsFloors"]]
    connected.sort(key=lambda item: item["level"])
    for lower, upper in zip(connected, connected[1:]):
        lower_id = f"{lift['id']}-{lower['id']}-entrance"
        upper_id = f"{lift['id']}-{upper['id']}-entrance"
        _add_edge(graph, lower_id, upper_id, "elevator-transition", {"step_free": True, "wheelchair_accessible": True}, distance=floor_height, walking_distance=0)

    return graph
