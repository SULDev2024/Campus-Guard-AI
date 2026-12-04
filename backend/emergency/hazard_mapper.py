from __future__ import annotations

from typing import Any


def map_hazards(graph, building: dict[str, Any], incidents: list[dict[str, Any]], risks: dict[str, Any],
                unavailable_elements: set[str] | None = None) -> list[dict[str, Any]]:
    """Associate evidence with graph edges by canonical location/element metadata."""
    unavailable_elements = unavailable_elements or set()
    associations: list[dict[str, Any]] = []
    room_ids = {room["id"] for floor in building["floors"] for room in floor["rooms"]}
    corridor_ids = {floor["corridor"]["id"] for floor in building["floors"]}
    exit_ids = {item["id"] for item in building["emergencyExits"]}
    core_ids = {item['id'] for item in building['stairs']} | {building['elevator']['id']}
    active = [item for item in incidents if item.get("status") in {"active", "acknowledged", "recovering"}
              and item.get('incidentType') not in {'sensor_failure', 'occupancy_anomaly'}]
    ranks = {'normal': 0, 'unknown': 1, 'warning': 2, 'high': 3, 'critical': 4}
    incident_by_location: dict[str, dict[str, Any]] = {}
    for incident in active:
        for location in incident.get("affectedLocationIds", []):
            if location in room_ids | corridor_ids | exit_ids | core_ids:
                previous = incident_by_location.get(location)
                if previous is None or ranks.get(incident.get('severity'), 0) > ranks.get(previous.get('severity'), 0):
                    incident_by_location[location] = incident
    for left, right, data in graph.edges(data=True):
        a, b = graph.nodes[left], graph.nodes[right]
        kind = data["connection_type"]
        element_ids = {a.get("associated_element_id"), b.get("associated_element_id")}
        # A room branch reaches the corridor spine, but a room fire does not
        # establish corridor involvement. Block room access/doorway only.
        evidence_ids = element_ids - room_ids if kind == 'corridor-connector' else element_ids
        location = next((value for value in element_ids if value in unavailable_elements), None)
        reason = "Administrator-controlled simulation override marks this building element unavailable." if location else None
        risk = "normal"
        incident = None
        if not location:
            location = max((value for value in evidence_ids if value in incident_by_location),
                           key=lambda value: ranks.get(incident_by_location[value].get('severity'), 0), default=None)
            incident = incident_by_location.get(location)
        if incident:
            risk = incident.get("severity", "warning")
            reason = f"Active simulated {incident.get('incidentType')} incident affects associated location {location}."
        elif not location:
            # Room hazards are local to their room access; floor risk alone does not close a floor.
            location = max((value for value in evidence_ids if value in risks),
                           key=lambda value: ranks.get(risks[value].get('riskLevel'), 1), default=None)
            assessment = risks.get(location) if location else None
            if assessment:
                risk = assessment.get("riskLevel", "unknown")
                if assessment.get("potentialIncidentType") == "sensor_failure" or assessment.get("dataQuality") in {"degraded", "unavailable"}:
                    risk = "unknown"
                if risk in {"warning", "high", "critical"}:
                    reason = f"Risk assessment for associated location {location} is {risk}."
        blocked = bool(location in unavailable_elements or (incident and risk in {"high", "critical"}))
        if risk in {'high', 'critical'}:
            blocked = True
        if risk == 'unknown' and risks.get(location, {}).get('dataQuality') in {'degraded', 'unavailable'}:
            blocked = True
            reason = 'Current sensor evidence for this associated location is incomplete; no acceptable departure/traversal is established.'
        if incident and incident.get("incidentType") in {"abnormal_shaking"}:
            blocked = True
            reason = "Coordinated simulated shaking requires post-event assessment before affected routes are considered."
        if location is None:
            risk = "unknown"
        associations.append({"fromNodeId": left, "toNodeId": right, "connectionType": kind,
            "fromNode": graph.nodes[left], "toNode": graph.nodes[right],
            "associatedLocationId": location, "riskLevel": risk, "available": not blocked,
            "blockingReason": reason if blocked else None, "reason": reason,
            "supportingIncidentId": incident.get("incidentId") if incident else None,
            "dataQuality": "simulated evidence" if incident else (risks.get(location, {}).get("dataQuality", "unknown") if location else "unknown"),
            "lastUpdatedAt": incident.get("lastUpdatedAt") if incident else risks.get(location, {}).get('timestamp')})
    return associations
