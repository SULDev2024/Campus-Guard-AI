from __future__ import annotations

import networkx as nx

from .config import EmergencyPolicy


def filtered_graph(graph: nx.Graph, associations: list[dict], profile: str, policy: EmergencyPolicy,
                   congestion: dict[frozenset[str], float] | None = None) -> nx.Graph:
    result = nx.Graph()
    result.add_nodes_from((node, dict(data)) for node, data in graph.nodes(data=True) if data.get("enabled", True) and not data.get('blocked'))
    by_edge = {frozenset((item["fromNodeId"], item["toNodeId"])): item for item in associations}
    congestion = congestion or {}
    for left, right, data in graph.edges(data=True):
        item = by_edge.get(frozenset((left, right)), {})
        kind = data["connection_type"]
        if left not in result or right not in result:
            continue
        if data.get("blocked") or not data.get("enabled", True) or not item.get("available", True):
            continue
        if kind == "elevator-transition" and not policy.elevators_allowed:
            continue
        if kind == 'stair-transition' and not policy.stairs_allowed:
            continue
        if profile in {"step_free", "assistance_required"} and not data.get("accessibility", {}).get("step_free", False):
            continue
        risk = item.get("riskLevel", "unknown")
        if risk in {"high", "critical"}:
            continue
        penalty = policy.warning_penalty_m if risk == "warning" else policy.unknown_penalty_m if risk == "unknown" else 0.0
        load = max(0.0, min(1.0, congestion.get(frozenset((left, right)), 0.0)))
        penalty += load * policy.congestion_penalty_max_m
        result.add_edge(left, right, **data, emergency_cost=float(data["distance_m"]) + penalty,
                        risk_penalty_m=penalty - load * policy.congestion_penalty_max_m,
                        congestion_penalty_m=load * policy.congestion_penalty_max_m,
                        availability="available", risk_level=risk)
    return result
