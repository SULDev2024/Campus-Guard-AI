from __future__ import annotations

from typing import Any

from .models import RISK_ORDER, RiskAssessment


class RiskEngine:
    """Produces explainable 0–100 prototype severity indexes, never probabilities."""

    def assess(self, building_id: str, timestamp: str, processed: dict[str, Any], rule_state: dict[str, Any],
               model_scores: dict[str, Any], shaking_level: str = "normal", shaking_score: int = 0) -> dict[str, Any]:
        locations: dict[str, RiskAssessment] = {}
        features = processed["locations"]
        for location_id, feature in features.items():
            state = rule_state["locations"].get(location_id, {})
            level = state.get("riskLevel", "unknown")
            score = int(state.get("riskScore", 0))
            reasons = list(state.get("reasons", []))
            anomaly = model_scores.get("environment", {}).get(location_id)
            incident_type = state.get("type")
            if anomaly and anomaly["isAnomaly"]:
                if level == "normal":
                    level, score, incident_type = "warning", 18, "environmental_anomaly"
                elif level not in {"unknown", "normal"}:
                    score = min(100, score + 5)
                reasons.append(f"Isolation Forest flagged an unusual environmental feature pattern (score {anomaly['anomalyScore']}; not a probability).")
            if feature["dataQuality"] == "degraded":
                reasons.append("Some sensor inputs are missing or unavailable; this assessment has reduced data coverage.")
            locations[location_id] = RiskAssessment(location_id, feature["floorId"], level, max(0, min(100, score)), incident_type,
                                                     feature["sensorIds"], reasons or ["Reliable readings remain within configured demonstration ranges."],
                                                     feature["dataQuality"], timestamp, "hybrid" if anomaly is not None else "rules")

        floors: dict[str, RiskAssessment] = {}
        floor_features = processed["floors"]
        for floor_id, floor in floor_features.items():
            candidates = [item for item in locations.values() if item.floor_id == floor_id]
            shaking = rule_state["shakingFloors"].get(floor_id, {})
            if shaking.get("active") and RISK_ORDER[shaking_level] > max((RISK_ORDER[x.risk_level] for x in candidates), default=-1):
                level, score, incident_type = shaking_level, shaking_score, "abnormal_shaking"
                reasons = ["Vibration sensors on this floor agree with sustained acceleration detected on multiple floors."]
            else:
                assessable = [item for item in candidates if item.risk_level != "unknown"]
                if not assessable and floor["reliableSensorCount"] == 0:
                    level, score, incident_type = "unknown", 0, None
                    reasons = ["Sensor data is unavailable; current floor conditions cannot be assessed."]
                else:
                    highest = max(assessable, key=lambda item: RISK_ORDER[item.risk_level], default=None)
                    level = highest.risk_level if highest else "unknown"
                    score = highest.risk_score if highest else 0
                    incident_type = highest.potential_incident_type if highest else None
                    reasons = list(dict.fromkeys(reason for item in assessable for reason in item.reasons))[:4]
                    if not reasons: reasons = ["No assessable room or corridor data is available."]
            quality = "unavailable" if floor["reliableSensorCount"] == 0 and all(x.data_quality == "unavailable" for x in candidates) else "good" if floor["dataQuality"] == "good" and all(x.data_quality == "good" for x in candidates) else "degraded"
            sensor_ids = list(dict.fromkeys([*floor["sensorIds"], *(sensor_id for item in candidates for sensor_id in item.relevant_sensor_ids)]))
            floors[floor_id] = RiskAssessment(floor_id, floor_id, level, score, incident_type, sensor_ids, reasons, quality, timestamp)

        floor_values = list(floors.values())
        assessable_floors = [item for item in floor_values if item.risk_level != "unknown"]
        if not assessable_floors:
            building = RiskAssessment(building_id, None, "unknown", 0, None, [],
                                      ["Sensor data is unavailable; overall building conditions cannot be assessed."], "unavailable", timestamp)
        else:
            highest = max(assessable_floors, key=lambda item: RISK_ORDER[item.risk_level])
            quality = "good" if all(item.data_quality == "good" for item in floor_values) else "degraded"
            reasons = list(dict.fromkeys(reason for item in assessable_floors for reason in item.reasons))[:5]
            building = RiskAssessment(building_id, None, highest.risk_level, highest.risk_score, highest.potential_incident_type,
                                      list(dict.fromkeys(sensor_id for item in assessable_floors for sensor_id in item.relevant_sensor_ids)),
                                      reasons, quality, timestamp)
        return {"building": building, "floors": floors, "locations": locations}

    @staticmethod
    def refresh_aggregates(risk: dict[str, Any]) -> None:
        for floor_id, floor in risk["floors"].items():
            locations = [item for item in risk["locations"].values() if item.floor_id == floor_id]
            known = [item for item in locations if item.risk_level != "unknown"]
            if floor.potential_incident_type != "abnormal_shaking" and known:
                strongest = max(known, key=lambda item: RISK_ORDER[item.risk_level])
                if RISK_ORDER[strongest.risk_level] > RISK_ORDER[floor.risk_level]:
                    floor.risk_level, floor.risk_score, floor.potential_incident_type = strongest.risk_level, strongest.risk_score, strongest.potential_incident_type
                    floor.reasons = list(strongest.reasons)
            if any(item.data_quality != "good" for item in locations):
                floor.data_quality = "degraded" if any(item.data_quality != "unavailable" for item in locations) else "unavailable"
        known_floors = [item for item in risk["floors"].values() if item.risk_level != "unknown"]
        building = risk["building"]
        if known_floors:
            strongest = max(known_floors, key=lambda item: RISK_ORDER[item.risk_level])
            building.risk_level = strongest.risk_level
            building.risk_score = strongest.risk_score
            building.potential_incident_type = strongest.potential_incident_type
            building.relevant_sensor_ids = list(dict.fromkeys(sensor_id for item in known_floors for sensor_id in item.relevant_sensor_ids))
            building.reasons = list(dict.fromkeys(reason for item in known_floors for reason in item.reasons))[:5]
            building.data_quality = "good" if all(item.data_quality == "good" for item in risk["floors"].values()) else "degraded"
