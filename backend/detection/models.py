from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


RISK_ORDER = {"unknown": -1, "normal": 0, "warning": 1, "high": 2, "critical": 3}


@dataclass(slots=True)
class RiskAssessment:
    location_id: str
    floor_id: str | None
    risk_level: str
    risk_score: int
    potential_incident_type: str | None
    relevant_sensor_ids: list[str]
    reasons: list[str]
    data_quality: str
    timestamp: str
    assessment_source: str = "hybrid"

    def to_dict(self) -> dict[str, Any]:
        return {
            "locationId": self.location_id,
            "floorId": self.floor_id,
            "riskLevel": self.risk_level,
            "riskScore": self.risk_score,
            "potentialIncidentType": self.potential_incident_type,
            "relevantSensorIds": self.relevant_sensor_ids,
            "reasons": self.reasons,
            "dataQuality": self.data_quality,
            "timestamp": self.timestamp,
            "assessmentSource": self.assessment_source,
        }


@dataclass(slots=True)
class Incident:
    incident_id: str
    incident_type: str
    severity: str
    building_id: str
    floor_ids: list[str]
    affected_location_ids: list[str]
    supporting_sensor_ids: list[str]
    detected_at: str
    last_updated_at: str
    status: str
    explanation: str
    data_source: str = "simulated"
    acknowledged_at: str | None = None
    resolved_at: str | None = None
    risk_assessment_history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        return {
            "incidentId": value["incident_id"], "incidentType": value["incident_type"],
            "severity": value["severity"], "buildingId": value["building_id"],
            "floorIds": value["floor_ids"], "affectedLocationIds": value["affected_location_ids"],
            "supportingSensorIds": value["supporting_sensor_ids"], "detectedAt": value["detected_at"],
            "lastUpdatedAt": value["last_updated_at"], "status": value["status"],
            "acknowledgedAt": value["acknowledged_at"], "resolvedAt": value["resolved_at"],
            "explanation": value["explanation"], "dataSource": value["data_source"],
            "riskAssessmentHistory": value["risk_assessment_history"],
        }


@dataclass(slots=True)
class DetectionEvent:
    incident_type: str
    severity: str
    building_id: str
    floor_ids: list[str]
    location_ids: list[str]
    sensor_ids: list[str]
    explanation: str
    score: int
    timestamp: str
    data_quality: str = "good"

    @property
    def correlation_key(self) -> str:
        return f"{self.incident_type}:{','.join(sorted(self.location_ids))}"
