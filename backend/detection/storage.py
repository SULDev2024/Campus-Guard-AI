from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sqlite3
from typing import Any


class DetectionStorage:
    def __init__(self, path: str | Path | None = None, retention_hours: int | None = None) -> None:
        default = Path(__file__).resolve().parents[2] / "data" / "sensor_history.sqlite3"
        self.path = Path(path or os.getenv("CAMPUSGUARD_SENSOR_DB", default))
        self.retention_hours = retention_hours or int(os.getenv("CAMPUSGUARD_DETECTION_RETENTION_HOURS", "168"))

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=NORMAL")
        return connection

    def initialize(self) -> None:
        connection = self._connect()
        try:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id TEXT PRIMARY KEY, correlation_key TEXT NOT NULL, incident_type TEXT NOT NULL,
                    severity TEXT NOT NULL, building_id TEXT NOT NULL, floor_ids TEXT NOT NULL,
                    affected_location_ids TEXT NOT NULL, supporting_sensor_ids TEXT NOT NULL,
                    detected_at TEXT NOT NULL, last_updated_at TEXT NOT NULL, status TEXT NOT NULL,
                    acknowledged_at TEXT, resolved_at TEXT, explanation TEXT NOT NULL, data_source TEXT NOT NULL,
                    risk_assessment_history TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS idx_incidents_status_detected ON incidents(status, detected_at);
                CREATE INDEX IF NOT EXISTS idx_incidents_type_severity ON incidents(incident_type, severity);
                CREATE TABLE IF NOT EXISTS incident_events (
                    id INTEGER PRIMARY KEY, incident_id TEXT NOT NULL, action TEXT NOT NULL,
                    severity TEXT NOT NULL, status TEXT NOT NULL, timestamp TEXT NOT NULL, detail TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS idx_incident_events_id_time ON incident_events(incident_id, timestamp);
                CREATE TABLE IF NOT EXISTS risk_assessment_history (
                    id INTEGER PRIMARY KEY, location_id TEXT NOT NULL, floor_id TEXT, risk_level TEXT NOT NULL,
                    risk_score INTEGER NOT NULL, incident_type TEXT, sensor_ids TEXT NOT NULL,
                    reasons TEXT NOT NULL, data_quality TEXT NOT NULL, timestamp TEXT NOT NULL, source TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS idx_risk_history_location_time ON risk_assessment_history(location_id, timestamp);
                CREATE TABLE IF NOT EXISTS detection_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL);
            """)
        finally:
            connection.close()

    @staticmethod
    def _incident_values(incident: dict[str, Any], correlation_key: str) -> tuple[Any, ...]:
        return (incident["incidentId"], correlation_key, incident["incidentType"], incident["severity"], incident["buildingId"],
                json.dumps(incident["floorIds"]), json.dumps(incident["affectedLocationIds"]), json.dumps(incident["supportingSensorIds"]),
                incident["detectedAt"], incident["lastUpdatedAt"], incident["status"], incident.get("acknowledgedAt"),
                incident.get("resolvedAt"), incident["explanation"], incident["dataSource"], json.dumps(incident["riskAssessmentHistory"]))

    def persist_cycle(self, incidents: list[tuple[dict[str, Any], str]], changes: list[dict[str, Any]],
                      assessments: list[dict[str, Any]], model_metadata: dict[str, Any],
                      persist_assessment_ids: set[str], timestamp: str) -> None:
        connection = self._connect()
        try:
            connection.executemany("""INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(incident_id) DO UPDATE SET severity=excluded.severity, floor_ids=excluded.floor_ids,
                affected_location_ids=excluded.affected_location_ids, supporting_sensor_ids=excluded.supporting_sensor_ids,
                last_updated_at=excluded.last_updated_at, status=excluded.status, acknowledged_at=excluded.acknowledged_at,
                resolved_at=excluded.resolved_at, explanation=excluded.explanation, risk_assessment_history=excluded.risk_assessment_history""",
                [self._incident_values(item, key) for item, key in incidents])
            connection.executemany("INSERT INTO incident_events(incident_id,action,severity,status,timestamp,detail) VALUES(?,?,?,?,?,?)",
                [(item["incident"]["incidentId"], item["action"], item["incident"]["severity"], item["incident"]["status"],
                  item["incident"]["lastUpdatedAt"], item["incident"]["explanation"]) for item in changes])
            connection.executemany("""INSERT INTO risk_assessment_history(location_id,floor_id,risk_level,risk_score,incident_type,sensor_ids,reasons,data_quality,timestamp,source)
                VALUES(?,?,?,?,?,?,?,?,?,?)""", [(item["locationId"], item["floorId"], item["riskLevel"], item["riskScore"],
                    item["potentialIncidentType"], json.dumps(item["relevantSensorIds"]), json.dumps(item["reasons"]),
                    item["dataQuality"], item["timestamp"], item["assessmentSource"]) for item in assessments if item["locationId"] in persist_assessment_ids])
            connection.execute("INSERT INTO detection_metadata(key,value,updated_at) VALUES('model',?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at",
                               (json.dumps(model_metadata), timestamp))
            cutoff = (datetime.now(timezone.utc) - timedelta(hours=self.retention_hours)).isoformat()
            connection.execute("DELETE FROM risk_assessment_history WHERE timestamp < ?", (cutoff,))
            connection.execute("DELETE FROM incident_events WHERE timestamp < ?", (cutoff,))
            connection.execute("DELETE FROM incidents WHERE status='resolved' AND resolved_at < ?", (cutoff,))
            connection.commit()
        finally:
            connection.close()

    def load_unresolved(self) -> list[dict[str, Any]]:
        connection = self._connect()
        try:
            rows = connection.execute("SELECT * FROM incidents WHERE status != 'resolved' ORDER BY detected_at").fetchall()
        finally:
            connection.close()
        output = []
        for row in rows:
            item = dict(row)
            for column, key in (("floor_ids", "floor_ids"), ("affected_location_ids", "affected_location_ids"),
                                ("supporting_sensor_ids", "supporting_sensor_ids"), ("risk_assessment_history", "risk_assessment_history")):
                item[key] = json.loads(item[column])
            output.append(item)
        return output

    def list_incidents(self, *, status: str | None = None, incident_type: str | None = None, severity: str | None = None,
                       limit: int = 50, offset: int = 0, active: bool = False) -> tuple[list[dict[str, Any]], int]:
        clauses, params = [], []
        if active: clauses.append("status != 'resolved'")
        if status: clauses.append("status=?"); params.append(status)
        if incident_type: clauses.append("incident_type=?"); params.append(incident_type)
        if severity: clauses.append("severity=?"); params.append(severity)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        connection = self._connect()
        try:
            count = connection.execute("SELECT COUNT(*) FROM incidents" + where, params).fetchone()[0]
            rows = connection.execute("SELECT * FROM incidents" + where + " ORDER BY detected_at DESC LIMIT ? OFFSET ?", [*params, limit, offset]).fetchall()
        finally:
            connection.close()
        return [self._decode_incident(dict(row)) for row in rows], count

    @staticmethod
    def _decode_incident(item: dict[str, Any]) -> dict[str, Any]:
        remap = {"incident_id": "incidentId", "incident_type": "incidentType", "building_id": "buildingId",
                 "floor_ids": "floorIds", "affected_location_ids": "affectedLocationIds", "supporting_sensor_ids": "supportingSensorIds",
                 "detected_at": "detectedAt", "last_updated_at": "lastUpdatedAt", "acknowledged_at": "acknowledgedAt",
                 "resolved_at": "resolvedAt", "data_source": "dataSource", "risk_assessment_history": "riskAssessmentHistory"}
        for key in ("floor_ids", "affected_location_ids", "supporting_sensor_ids", "risk_assessment_history"):
            item[key] = json.loads(item[key])
        return {remap.get(key, key): value for key, value in item.items() if key != "correlation_key"}

    def incident(self, incident_id: str) -> dict[str, Any] | None:
        connection = self._connect()
        try:
            row = connection.execute("SELECT * FROM incidents WHERE incident_id=?", (incident_id,)).fetchone()
        finally:
            connection.close()
        return self._decode_incident(dict(row)) if row else None

    def history(self, incident_id: str, limit: int = 100) -> list[dict[str, Any]]:
        connection = self._connect()
        try:
            rows = connection.execute("SELECT action,severity,status,timestamp,detail FROM incident_events WHERE incident_id=? ORDER BY timestamp DESC LIMIT ?", (incident_id, limit)).fetchall()
        finally:
            connection.close()
        return [dict(row) for row in reversed(rows)]

    def persist_acknowledgment(self, incident: dict[str, Any], correlation_key: str, timestamp: str) -> None:
        connection = self._connect()
        try:
            connection.execute("""INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(incident_id) DO UPDATE SET
                status=excluded.status, acknowledged_at=excluded.acknowledged_at,last_updated_at=excluded.last_updated_at,
                risk_assessment_history=excluded.risk_assessment_history""", self._incident_values(incident, correlation_key))
            connection.execute("INSERT INTO incident_events(incident_id,action,severity,status,timestamp,detail) VALUES(?,?,?,?,?,?)",
                               (incident["incidentId"], "acknowledged", incident["severity"], incident["status"], timestamp, incident["explanation"]))
            connection.commit()
        finally:
            connection.close()
