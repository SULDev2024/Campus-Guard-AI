from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import networkx as nx

from navigation.router import _oriented_edge_path, _compose_steps
from .accessibility import profile_status
from .config import POLICY
from .graph_policy import filtered_graph


def now():
    return datetime.now(timezone.utc).isoformat()


def calculate_emergency_route(graph: nx.Graph, source: str, building: dict[str, Any], associations: list[dict],
                              profile: str = "standard", congestion: dict | None = None,
                              shaking_active: bool = False, shaking_cleared: bool = False,
                              policy=POLICY) -> dict[str, Any]:
    if source not in graph:
        raise ValueError(f"Unknown navigation location: {source}")
    if shaking_active:
        return {"status": "guidance_paused", "available": False, "sourceId": source,
                "message": "Coordinated simulated shaking is active. Route guidance is paused; Drop, Cover, and Hold On. Follow authorized emergency guidance."}
    if shaking_cleared is False and any(a.get("riskLevel") in {"high", "critical"} and a.get("connectionType") == "stair-transition" for a in associations):
        # Existing high risk connections are still excluded by their mapped risk; clearance never fabricates availability.
        pass
    usable = filtered_graph(graph, associations, profile, policy, congestion)
    if source not in usable:
        return {"status": "unavailable", "available": False, "sourceId": source,
                "message": "No available modeled evacuation route. The selected location is not connected to a permitted route.", "restrictions": ["Starting location is affected by an active restriction or has no permitted connection."]}
    exits = [item["id"] for item in building["emergencyExits"]]
    candidates = []
    for exit_id in exits:
        if exit_id not in usable:
            continue
        if any(not a.get('available', True) and exit_id in {a['fromNodeId'], a['toNodeId']} for a in associations):
            continue
        try:
            path = nx.shortest_path(usable, source, exit_id, weight="emergency_cost", method="dijkstra")
        except nx.NetworkXNoPath:
            continue
        cost = nx.path_weight(usable, path, weight="emergency_cost")
        candidates.append((cost, exit_id, path))
    candidates.sort(key=lambda value: (value[0], value[1]))
    accessibility_status, accessibility_message = profile_status(profile, graph.nodes[source].get("floor_id", ""), bool(candidates))
    if accessibility_status == "assistance_required":
        return {"status": accessibility_status, "available": False, "sourceId": source, "message": accessibility_message,
                "assistanceRecommended": True, "routes": []}
    if not candidates:
        restrictions = [item["blockingReason"] for item in associations if item.get("blockingReason")]
        return {"status": "unavailable", "available": False, "sourceId": source,
                "message": "No available modeled evacuation route. Follow authorized emergency personnel and established emergency procedures.",
                "restrictions": list(dict.fromkeys(restrictions))[:12], "routes": []}
    edge_map = {frozenset((item["fromNodeId"], item["toNodeId"])): item for item in associations}
    results = []
    for cost, exit_id, path in candidates:
        nodes = [{"id": node_id, **graph.nodes[node_id]} for node_id in path]
        segments = []
        risk_cost = congestion_cost = distance = time_s = 0.0
        for index, (left, right) in enumerate(zip(path, path[1:])):
            edge = usable.edges[left, right]
            item = edge_map.get(frozenset((left, right)), {})
            dist = float(edge["distance_m"])
            distance += dist
            risk_cost += edge["risk_penalty_m"]
            congestion_cost += edge["congestion_penalty_m"]
            time_s += dist / (0.72 if edge["connection_type"] == "stair-transition" else policy.walking_speed_mps)
            a, b = graph.nodes[left], graph.nodes[right]
            segments.append({"index": index, "fromNodeId": left, "toNodeId": right,
                "connectionType": edge["connection_type"], "floorId": a["floor_id"] if a["floor_id"] == b["floor_id"] else None,
                "fromFloorId": a["floor_id"], "toFloorId": b["floor_id"],
                "elementId": a.get("associated_element_id") if edge["connection_type"] == "stair-transition" else None,
                "distanceM": round(dist, 2), "walkingDistanceM": round(edge["walking_distance_m"], 2),
                "coordinates": _oriented_edge_path(graph, left, right, edge), "riskLevel": item.get("riskLevel", "unknown")})
        floors = list(dict.fromkeys(node["floor_id"] for node in nodes))
        route = {"available": True, "routeId": str(uuid4()), "sourceId": source,
            "destinationId": exit_id, "destination": graph.nodes[exit_id]["label"], "source": graph.nodes[source]["label"],
            "nodes": nodes, "coordinates": [node["coordinates"] for node in nodes], "segments": segments,
            "steps": _compose_steps(graph, segments), "floorsInvolved": floors,
            "totalDistanceM": round(distance, 2), "estimatedTravelTimeSeconds": round(time_s),
            "modeledCostM": round(cost, 2), "riskPenaltyM": round(risk_cost, 2),
            "congestionPenaltyM": round(congestion_cost, 2), "dataQualityLimitations": sorted({item.get("dataQuality", "unknown") for item in associations if item.get("riskLevel") == "unknown"}),
            "staircasesUsed": sorted({s['elementId'] for s in segments if s['connectionType'] == 'stair-transition'}),
            "recommendedReason": "Selected as the lowest weighted-cost modeled route among currently available exits. " +
                ' '.join(dict.fromkeys(a['blockingReason'] for a in associations if a.get('blockingReason'))), "calculatedAt": now()}
        results.append(route)
    return {"status": "available", "available": True, "sourceId": source, "preferredRoute": results[0],
            "alternativeRoutes": results[1:], "selectedExit": results[0]["destinationId"],
            "message": "Available modeled evacuation route. Simulation only; follow authorized emergency guidance."}
