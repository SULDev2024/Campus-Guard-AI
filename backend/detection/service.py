from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from .anomaly_model import IsolationForestModels
from .config import DetectionConfig
from .incidents import IncidentManager
from .models import DetectionEvent, RISK_ORDER
from .preprocessing import SensorPreprocessor
from .risk_engine import RiskEngine
from .rules import RuleDetector
from .storage import DetectionStorage
from .websocket import IncidentWebSocketHub


class DetectionService:
    def __init__(self, building: dict[str, Any], registry: dict[str, Any], storage: DetectionStorage | None = None,
                 config: DetectionConfig | None = None) -> None:
        self.building = building
        self.config = config or DetectionConfig.from_environment()
        self.storage = storage or DetectionStorage()
        self.preprocessor = SensorPreprocessor(building, registry, self.config)
        self.rules = RuleDetector(building, self.config)
        self.model = IsolationForestModels(self.config)
        self.risk_engine = RiskEngine()
        self.incidents = IncidentManager(building["buildingId"], self.config)
        self.hub = IncidentWebSocketHub()
        self.sequence = 0
        self.running = False
        self.last_analyzed_at: str | None = None
        self.last_storage_error: str | None = None
        self.current: dict[str, Any] = {"building": None, "floors": {}, "locations": {}}
        self.latest_model_scores: dict[str, Any] = {}
        self.lock = asyncio.Lock()
        self._last_assessment_write: dict[str, tuple[str, int, float]] = {}
        self._anomaly_counters: dict[str, int] = {}
        self.emergency_service = None
        self._last_emergency_signature = None
        self.latest_features = {}

    @staticmethod
    def timestamp() -> str:
        return datetime.now(timezone.utc).isoformat()

    async def start(self) -> None:
        if self.running:
            return
        try:
            await asyncio.to_thread(self.storage.initialize)
            self.incidents.restore(await asyncio.to_thread(self.storage.load_unresolved))
            await asyncio.to_thread(self.model.load_or_train)
            self.running = True
        except Exception as error:
            self.running = True
            self.last_storage_error = str(error)
            self.model.metadata = {"available": False, "status": "fallback_rules_only", "error": str(error), "version": self.config.model_version}

    async def stop(self) -> None:
        self.running = False

    def _score_models(self, processed: dict[str, Any]) -> tuple[dict[str, Any], list[DetectionEvent]]:
        scores: dict[str, Any] = {"environment": {}, "vibration": None}
        events: list[DetectionEvent] = []
        now = processed["timestamp"]
        for location_id, item in processed["locations"].items():
            vector = [item["temperature"], item["temperatureRate"], item["smoke"], item["smokeRate"], item["co2"], item["temperatureAverage"], item["smokeAverage"]]
            if any(value is None for value in vector):
                continue
            result = self.model.score_environment([float(value) for value in vector])
            if result:
                scores["environment"][location_id] = result
                anomaly_key = f"environment:{location_id}"
                confirmed_anomaly = result["isAnomaly"] and result["anomalyScore"] >= self.config.anomaly_min_score
                self._anomaly_counters[anomaly_key] = min(100, self._anomaly_counters.get(anomaly_key, 0) + 1) if confirmed_anomaly else 0
                if self._anomaly_counters[anomaly_key] >= self.config.anomaly_event_persistence and result["anomalyScore"] >= self.config.anomaly_min_score * 1.5:
                    events.append(DetectionEvent("environmental_anomaly", "warning", self.building["buildingId"], [item["floorId"]], [location_id], item["sensorIds"],
                        "The model found an unusual environmental feature pattern; rule evidence does not classify this as fire.", 22, now, item["dataQuality"]))
        floor_values = list(processed["floors"].values())
        available = [value for item in floor_values for value in item["values"]]
        if available:
            elevated = [value for value in available if value >= self.config.shaking_sensor_threshold_g]
            active_floor_count = sum(1 for item in floor_values if item["mean"] is not None and item["mean"] >= self.config.shaking_sensor_threshold_g)
            vibration_observations = [(sensor_id, list(self.preprocessor.samples[sensor_id])) for sensor_id in self.preprocessor.registry
                                      if self.preprocessor.registry[sensor_id].sensor_type == "vibration" and self.preprocessor.samples[sensor_id]]
            persistent_count = sum(1 for _, observations in vibration_observations
                                   if len(observations) >= 3 and all(value["value"] >= self.config.shaking_sensor_threshold_g for value in observations[-3:]))
            vector = [sum(available) / len(available), max(available),
                      sum(item["variability"] or 0 for item in floor_values) / max(1, sum(item["reliableSensorCount"] for item in floor_values)),
                      persistent_count / max(1, len(vibration_observations)), active_floor_count / max(1, len(floor_values))]
            scores["vibration"] = self.model.score_vibration(vector)
            vibration_anomaly = bool(scores["vibration"] and scores["vibration"]["isAnomaly"] and scores["vibration"]["anomalyScore"] >= self.config.anomaly_min_score)
            self._anomaly_counters["vibration"] = min(100, self._anomaly_counters.get("vibration", 0) + 1) if vibration_anomaly else 0
            if self._anomaly_counters["vibration"] >= self.config.anomaly_event_persistence and active_floor_count < self.config.shaking_min_floors:
                active = [(floor_id, item) for floor_id, item in processed["floors"].items()
                          if item["peak"] is not None and item["peak"] >= self.config.shaking_sensor_threshold_g]
                for floor_id, item in active:
                    events.append(DetectionEvent("isolated_vibration_anomaly", "warning", self.building["buildingId"], [floor_id], [floor_id], item["sensorIds"],
                        "An unusual vibration pattern is isolated to this floor and does not meet coordinated shaking criteria.", 20, now, item["dataQuality"]))
        return scores, events

    def _assess_sync(self, readings: list[dict[str, Any]]) -> dict[str, Any]:
        processed = self.preprocessor.ingest(readings)
        events, rule_state = self.rules.analyze(processed)
        scores, model_events = self._score_models(processed)
        events.extend(model_events)
        shaking_level = next((item.severity for item in events if item.incident_type == "abnormal_shaking"), "normal")
        shaking_score = next((item.score for item in events if item.incident_type == "abnormal_shaking"), 0)
        # A model-only vibration anomaly may color one floor as a warning, never classify coordinated shaking.
        for event in model_events:
            if event.incident_type == "isolated_vibration_anomaly":
                floor_id = event.floor_ids[0]
                rule_state["shakingFloors"][floor_id]["modelWarning"] = True
        risk = self.risk_engine.assess(self.building["buildingId"], processed["timestamp"], processed, rule_state, scores, shaking_level, shaking_score)
        for event in model_events:
            if event.incident_type == "isolated_vibration_anomaly":
                floor = risk["floors"].get(event.floor_ids[0])
                if floor and RISK_ORDER[floor.risk_level] < RISK_ORDER["warning"]:
                    floor.risk_level, floor.risk_score, floor.potential_incident_type = "warning", 20, event.incident_type
                    floor.reasons = [event.explanation]
        for item in processed["invalidSensors"]:
            if item.get("locationId") in risk["locations"]:
                assessment = risk["locations"][item["locationId"]]
                if assessment.data_quality == "degraded" and assessment.risk_level == "normal":
                    assessment.risk_level, assessment.risk_score = "warning", 18
                    assessment.potential_incident_type = "sensor_failure"
                    assessment.reasons = ["One or more sensors are offline, stale, or invalid; current evidence is incomplete."]
        self.risk_engine.refresh_aggregates(risk)
        return {"processed": processed, "events": events, "scores": scores, "risk": risk}

    def _assessment_rows_to_persist(self, risk: dict[str, Any], monotonic_now: float) -> tuple[list[dict[str, Any]], set[str]]:
        assessments = [a.to_dict() for group in ("building", "floors", "locations") for a in
                       ([risk[group]] if group == "building" else risk[group].values())]
        keep: set[str] = set()
        for item in assessments:
            previous = self._last_assessment_write.get(item["locationId"])
            signature = (item["riskLevel"], item["riskScore"] // 5)
            if previous is None or (previous[0], previous[1]) != signature or monotonic_now - previous[2] >= self.config.assessment_persist_seconds:
                keep.add(item["locationId"])
                self._last_assessment_write[item["locationId"]] = (*signature, monotonic_now)
        return assessments, keep

    async def process(self, readings: list[dict[str, Any]]) -> None:
        if not self.running:
            return
        async with self.lock:
            self.sequence += 1
            try:
                result = await asyncio.to_thread(self._assess_sync, readings)
                timestamp = result["processed"]["timestamp"]
                qualities = {key: item["dataQuality"] for key, item in result["processed"]["locations"].items()}
                qualities.update({key: item["dataQuality"] for key, item in result["processed"]["floors"].items()})
                incidents, changes = await self.incidents.apply(result["events"], qualities, timestamp)
                self.current = result["risk"]
                self.latest_features = result['processed']['locations']
                self.latest_model_scores = result["scores"]
                self.last_analyzed_at = timestamp
                rows, write_ids = self._assessment_rows_to_persist(self.current, asyncio.get_running_loop().time())
                correlation = {value: key for key, value in self.incidents.correlations.items()}
                serialized = [(incident.to_dict(), correlation.get(incident.incident_id, f"{incident.incident_type}:{','.join(sorted(incident.affected_location_ids))}")) for incident in incidents]
                try:
                    await asyncio.to_thread(self.storage.persist_cycle, serialized, changes, rows, self.model.metadata, write_ids, timestamp)
                    self.last_storage_error = None
                except Exception as storage_error:
                    # A storage outage must not make the live detector stop analyzing readings.
                    self.last_storage_error = str(storage_error)
                if changes:
                    for change in changes:
                        await self._publish("incident_update", {"incident": change["incident"], "action": change["action"]}, timestamp)
                await self._publish("assessment_update", self.snapshot_payload(include_type="assessment"), timestamp)
                if self.emergency_service is not None:
                    signature = (
                        tuple(sorted((item.incident_id, item.severity, item.status, tuple(item.affected_location_ids))
                                     for item in self.incidents.list(active_only=True))),
                        tuple(sorted((key, value.risk_level, value.data_quality) for key, value in self.current["locations"].items())),
                        tuple(sorted((key, int((value.get('occupancy') or 0) // 10)) for key, value in self.latest_features.items())),
                    )
                    if signature != self._last_emergency_signature:
                        self._last_emergency_signature = signature
                        await self.emergency_service.refresh_sessions("risk_or_incident_update")
                        await self.emergency_service.broadcast({"type": "emergency_state", "state": self.emergency_service.state(), "timestamp": timestamp})
            except Exception as error:
                self.last_storage_error = str(error)
                await self._publish("engine_error", {"status": self.status(), "message": str(error)}, self.timestamp())

    def snapshot_payload(self, include_type: str = "snapshot") -> dict[str, Any]:
        return {"type": include_type, "sequence": self.sequence, "timestamp": self.timestamp(),
                "detectionStatus": self.status(), "buildingRisk": self.current["building"].to_dict() if self.current["building"] else None,
                "floorRisks": [item.to_dict() for item in self.current["floors"].values()],
                "locationRisks": [item.to_dict() for item in self.current["locations"].values()],
                "activeIncidents": [item.to_dict() for item in self.incidents.list(active_only=True)]}

    def snapshot_message(self) -> dict[str, Any]:
        return self.snapshot_payload("snapshot")

    def status(self) -> dict[str, Any]:
        active = self.incidents.list(active_only=True)
        return {"status": "running" if self.running else "starting", "lastAnalyzedAt": self.last_analyzed_at,
                "sequence": self.sequence, "windowSize": self.config.rolling_window,
                "staleAfterSeconds": self.config.stale_after_seconds, "model": self.model.metadata,
                "modelFallback": not self.model.metadata.get("available", False), "ruleEngine": "ready",
                "sensorDataQuality": self.current["building"].data_quality if self.current["building"] else "unknown",
                "activeIncidentCount": len(active), "storageStatus": "degraded" if self.last_storage_error else "ready",
                "storageError": self.last_storage_error, "dataSource": "simulated prototype"}

    async def _publish(self, message_type: str, payload: dict[str, Any], timestamp: str) -> None:
        await self.hub.publish({"type": message_type, "sequence": self.sequence, "timestamp": timestamp, **payload})

    async def acknowledge(self, incident_id: str) -> dict[str, Any] | None:
        incident, change = await self.incidents.acknowledge(incident_id)
        if incident is None:
            return None
        if change:
            key = next((key for key, value in self.incidents.correlations.items() if value == incident_id), f"{incident.incident_type}:{','.join(sorted(incident.affected_location_ids))}")
            await asyncio.to_thread(self.storage.persist_acknowledgment, incident.to_dict(), key, incident.last_updated_at)
            await self._publish("incident_update", {"incident": incident.to_dict(), "action": "acknowledged"}, incident.last_updated_at)
        return incident.to_dict()
