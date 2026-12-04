from __future__ import annotations

from datetime import datetime, timezone
import uuid
from typing import Any

from .config import DetectionConfig
from .models import DetectionEvent, Incident


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class IncidentManager:
    def __init__(self, building_id: str, config: DetectionConfig) -> None:
        self.building_id = building_id
        self.config = config
        self.incidents: dict[str, Incident] = {}
        self.correlations: dict[str, str] = {}
        self.recovery_ticks: dict[str, int] = {}
        self.lock = __import__("asyncio").Lock()

    def restore(self, rows: list[dict[str, Any]]) -> None:
        for row in rows:
            item = Incident(
                incident_id=row["incident_id"], incident_type=row["incident_type"], severity=row["severity"],
                building_id=row["building_id"], floor_ids=row["floor_ids"], affected_location_ids=row["affected_location_ids"],
                supporting_sensor_ids=row["supporting_sensor_ids"], detected_at=row["detected_at"],
                last_updated_at=row["last_updated_at"], status=row["status"], explanation=row["explanation"],
                data_source=row["data_source"], acknowledged_at=row.get("acknowledged_at"), resolved_at=row.get("resolved_at"),
                risk_assessment_history=row.get("risk_assessment_history", []))
            self.incidents[item.incident_id] = item
            if item.status != "resolved":
                key = row.get("correlation_key") or f"{item.incident_type}:{','.join(sorted(item.affected_location_ids))}"
                self.correlations[key] = item.incident_id

    async def apply(self, candidates: list[DetectionEvent], location_quality: dict[str, str], timestamp: str) -> tuple[list[Incident], list[dict[str, Any]]]:
        changes: list[dict[str, Any]] = []
        seen_keys: set[str] = set()
        async with self.lock:
            for event in candidates:
                key = event.correlation_key
                seen_keys.add(key)
                incident_id = self.correlations.get(key)
                incident = self.incidents.get(incident_id or "")
                if incident is None or incident.status == "resolved":
                    incident = Incident(
                        incident_id=f"inc-{uuid.uuid4().hex[:12]}", incident_type=event.incident_type,
                        severity=event.severity, building_id=event.building_id, floor_ids=sorted(set(event.floor_ids)),
                        affected_location_ids=sorted(set(event.location_ids)), supporting_sensor_ids=sorted(set(event.sensor_ids)),
                        detected_at=event.timestamp, last_updated_at=event.timestamp, status="active", explanation=event.explanation,
                        risk_assessment_history=[{"timestamp": event.timestamp, "severity": event.severity, "riskScore": event.score, "reason": event.explanation}])
                    self.incidents[incident.incident_id] = incident
                    self.correlations[key] = incident.incident_id
                    self.recovery_ticks[incident.incident_id] = 0
                    changes.append({"action": "created", "incident": incident.to_dict()})
                    continue
                before = (incident.severity, incident.status, incident.explanation, incident.supporting_sensor_ids)
                if incident.severity != event.severity:
                    if {"warning": 1, "high": 2, "critical": 3}[event.severity] > {"warning": 1, "high": 2, "critical": 3}[incident.severity]:
                        incident.severity = event.severity
                        incident.risk_assessment_history.append({"timestamp": timestamp, "severity": event.severity, "riskScore": event.score, "reason": event.explanation})
                        changes.append({"action": "severity_changed", "incident": incident.to_dict()})
                if incident.status == "recovering":
                    incident.status = "acknowledged" if incident.acknowledged_at else "active"
                    changes.append({"action": "evidence_returned", "incident": incident.to_dict()})
                incident.floor_ids = sorted(set(incident.floor_ids + event.floor_ids))
                incident.affected_location_ids = sorted(set(incident.affected_location_ids + event.location_ids))
                incident.supporting_sensor_ids = sorted(set(incident.supporting_sensor_ids + event.sensor_ids))
                incident.explanation = event.explanation
                incident.last_updated_at = timestamp
                self.recovery_ticks[incident.incident_id] = 0
                after = (incident.severity, incident.status, incident.explanation, incident.supporting_sensor_ids)
                if before != after and not any(change["incident"]["incidentId"] == incident.incident_id for change in changes):
                    changes.append({"action": "updated", "incident": incident.to_dict()})

            for incident in self.incidents.values():
                if incident.status == "resolved" or incident.incident_id not in self.recovery_ticks:
                    continue
                key = next((k for k, value in self.correlations.items() if value == incident.incident_id), "")
                if key in seen_keys:
                    continue
                # Data outage is not evidence of recovery. Require complete fresh coverage for every affected place.
                locations = incident.affected_location_ids
                if incident.incident_type == "abnormal_shaking":
                    coverage_ok = all(location_quality.get(floor_id) == "good" for floor_id in incident.floor_ids)
                elif incident.incident_type == "sensor_failure":
                    coverage_ok = bool(incident.supporting_sensor_ids) and all(location_quality.get(location_id) == "good" for location_id in locations)
                else:
                    coverage_ok = bool(locations) and all(location_quality.get(location_id) == "good" for location_id in locations)
                if not coverage_ok:
                    continue
                self.recovery_ticks[incident.incident_id] += 1
                if incident.status != "recovering":
                    incident.status = "recovering"
                    incident.last_updated_at = timestamp
                    changes.append({"action": "recovering", "incident": incident.to_dict()})
                if self.recovery_ticks[incident.incident_id] >= self.config.incident_recovery_persistence:
                    incident.status = "resolved"
                    incident.resolved_at = timestamp
                    incident.last_updated_at = timestamp
                    incident.risk_assessment_history.append({"timestamp": timestamp, "severity": incident.severity, "riskScore": 0, "reason": "Fresh readings remained within recovery conditions for the configured persistence period."})
                    changes.append({"action": "resolved", "incident": incident.to_dict()})
                    self.recovery_ticks.pop(incident.incident_id, None)
            return list(self.incidents.values()), changes

    async def acknowledge(self, incident_id: str, timestamp: str | None = None) -> tuple[Incident | None, dict[str, Any] | None]:
        async with self.lock:
            incident = self.incidents.get(incident_id)
            if incident is None:
                return None, None
            if incident.status == "resolved":
                return incident, None
            if incident.acknowledged_at:
                return incident, None
            timestamp = timestamp or now_iso()
            incident.status = "acknowledged"
            incident.acknowledged_at = timestamp
            incident.last_updated_at = timestamp
            incident.risk_assessment_history.append({"timestamp": timestamp, "severity": incident.severity, "riskScore": None, "reason": "Incident acknowledged by an operator; readings and detection remain active."})
            return incident, {"action": "acknowledged", "incident": incident.to_dict()}

    def list(self, active_only: bool = False) -> list[Incident]:
        items = list(self.incidents.values())
        if active_only:
            items = [item for item in items if item.status != "resolved"]
        return sorted(items, key=lambda item: item.detected_at, reverse=True)
