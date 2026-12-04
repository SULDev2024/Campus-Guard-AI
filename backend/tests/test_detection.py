from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from fastapi import FastAPI, HTTPException
from fastapi.routing import APIRoute

from detection.anomaly_model import IsolationForestModels
from detection.config import DetectionConfig
from detection.incidents import IncidentManager
from detection.models import DetectionEvent
from detection.preprocessing import SensorPreprocessor
from detection.risk_engine import RiskEngine
from detection.routes import create_detection_router
from detection.rules import RuleDetector
from detection.service import DetectionService
from detection.storage import DetectionStorage
from detection.websocket import IncidentWebSocketHub
from sensors.registry import build_sensor_registry
from sensors.simulator import SensorEngine


ROOT = Path(__file__).resolve().parents[2]
BUILDING = json.loads((ROOT / "frontend" / "src" / "data" / "building.json").read_text(encoding="utf-8"))


def make_features(temp: float = 23, smoke: float = 2, temp_rate: float = 0, smoke_rate: float = 0) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    locations = {}
    floors = {}
    for floor in BUILDING["floors"]:
        for room in floor["rooms"]:
            location = room["id"]
            locations[location] = {"locationId": location, "floorId": floor["id"], "label": f"Room {room['number']}", "kind": "room",
                "capacity": 30, "expectedSensorCount": 4, "reliableSensorCount": 4,
                "sensorIds": [f"sensor-{kind}-{location}" for kind in ("temperature", "smoke", "air_quality", "occupancy")],
                "dataQuality": "good", "temperature": 23.0, "temperatureRate": 0.0, "temperatureAverage": 23.0,
                "temperatureMinimum": 22.0, "temperatureMaximum": 24.0, "smoke": 2.0, "smokeRate": 0.0,
                "smokeAverage": 2.0, "smokeMinimum": 1.0, "smokeMaximum": 3.0, "co2": 650.0, "occupancy": 8.0}
        corridor = floor["corridor"]
        locations[corridor["id"]] = {"locationId": corridor["id"], "floorId": floor["id"], "label": "Corridor", "kind": "corridor",
            "capacity": None, "expectedSensorCount": 4, "reliableSensorCount": 4, "sensorIds": [], "dataQuality": "good",
            "temperature": 23.0, "temperatureRate": 0.0, "temperatureAverage": 23.0, "temperatureMinimum": 22.0,
            "temperatureMaximum": 24.0, "smoke": 2.0, "smokeRate": 0.0, "smokeAverage": 2.0,
            "smokeMinimum": 1.0, "smokeMaximum": 3.0, "co2": 650.0, "occupancy": None}
        floors[floor["id"]] = {"floorId": floor["id"], "sensorIds": [f"sensor-vibration-{floor['id']}-{i}" for i in (1, 2)],
            "values": [0.004, 0.005], "mean": 0.0045, "peak": 0.005, "variability": 0.001,
            "dataQuality": "good", "expectedSensorCount": 2, "reliableSensorCount": 2}
    locations["room-203"].update(temperature=temp, smoke=smoke, temperatureRate=temp_rate, smokeRate=smoke_rate,
                                  temperatureAverage=temp, smokeAverage=smoke)
    return {"timestamp": now, "locations": locations, "floors": floors, "invalidSensors": [], "health": {}}


class DetectionRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = DetectionConfig(fire_warning_persistence=2, fire_high_persistence=3, fire_critical_persistence=3,
                                      shaking_warning_persistence=3, shaking_high_persistence=3, shaking_critical_persistence=4)
        self.registry = build_sensor_registry(BUILDING, seed=42)
        self.detector = RuleDetector(BUILDING, self.config)

    def test_normal_operation_has_no_fire_or_shaking_events(self) -> None:
        events, _ = self.detector.analyze(make_features())
        self.assertFalse([event for event in events if event.incident_type in {"potential_fire", "abnormal_shaking"}])

    def test_persistence_does_not_emit_fire_after_evidence_returns_to_normal(self):
        for _ in range(20): self.detector.analyze(make_features(temp=76, smoke=52))
        events, _ = self.detector.analyze(make_features())
        self.assertFalse(any(e.incident_type == 'potential_fire' for e in events))

    def test_persistent_full_occupancy_remains_detectable(self) -> None:
        features = make_features()
        for item in features["locations"].values():
            if item["kind"] == "room":
                item["capacity"], item["occupancy"] = 30, 30
        events = []
        for _ in range(5):
            events, _ = self.detector.analyze(features)
        self.assertTrue(any(event.incident_type == "occupancy_anomaly" for event in events))

    def test_single_temperature_smoke_spike_does_not_create_an_incident(self) -> None:
        self.detector.analyze(make_features(temp=90, smoke=60))
        events, _ = self.detector.analyze(make_features())
        self.assertFalse([event for event in events if event.incident_type == "potential_fire"])

    def test_persistent_corroborated_fire_escalates_by_evidence(self) -> None:
        first, _ = self.detector.analyze(make_features(temp=50, smoke=25))
        second, _ = self.detector.analyze(make_features(temp=52, smoke=27))
        self.detector.analyze(make_features(temp=76, smoke=52))
        self.detector.analyze(make_features(temp=76, smoke=52))
        third, _ = self.detector.analyze(make_features(temp=76, smoke=52))
        self.assertFalse(first)
        self.assertEqual([item.severity for item in second], ["warning"])
        event = next(item for item in third if item.incident_type == "potential_fire")
        self.assertEqual(event.severity, "critical")
        self.assertIn("room-203", event.location_ids)
        self.assertIn("temperature", event.explanation.lower())

    def test_sustained_single_sensor_temperature_is_warning_not_high_fire(self) -> None:
        self.detector.analyze(make_features(temp=36, smoke=2))
        events, _ = self.detector.analyze(make_features(temp=37, smoke=2))
        event = next(item for item in events if item.incident_type == "potential_fire")
        self.assertEqual(event.severity, "warning")

    def test_coordinated_vibration_requires_multiple_floors_and_persistence(self) -> None:
        processed = make_features()
        for floor in processed["floors"].values():
            floor["values"] = [0.2, 0.22]
            floor["mean"] = 0.21
            floor["peak"] = 0.22
        self.detector.analyze(processed)
        self.detector.analyze(processed)
        events, _ = self.detector.analyze(processed)
        event = next(item for item in events if item.incident_type == "abnormal_shaking")
        self.assertEqual(event.severity, "high")
        self.assertEqual(len(event.floor_ids), 3)

    def test_isolated_vibration_spike_is_not_coordinated_shaking(self) -> None:
        processed = make_features()
        floor = processed["floors"]["floor-2"]
        floor["values"] = [0.5, 0.005]
        floor["mean"] = 0.2525
        floor["peak"] = 0.5
        for _ in range(4):
            events, _ = self.detector.analyze(processed)
            self.assertFalse([item for item in events if item.incident_type == "abnormal_shaking"])


class PreprocessingTests(unittest.TestCase):
    def test_missing_and_offline_values_are_unknown_not_zero_or_safe(self) -> None:
        registry = build_sensor_registry(BUILDING, seed=7)
        config = DetectionConfig()
        preprocessor = SensorPreprocessor(BUILDING, registry, config)
        readings = [sensor.public("offline") for sensor in registry.values()]
        processed = preprocessor.ingest(readings)
        events, states = RuleDetector(BUILDING, config).analyze(processed)
        assessments = RiskEngine().assess(BUILDING["buildingId"], processed["timestamp"], processed, states, {})
        self.assertEqual(processed["locations"]["room-203"]["temperature"], None)
        self.assertEqual(assessments["locations"]["room-203"].risk_level, "unknown")
        self.assertEqual(assessments["building"].risk_level, "unknown")
        self.assertFalse([event for event in events if event.incident_type in {"potential_fire", "abnormal_shaking"}])

    def test_preprocessor_calculates_rates_and_rolling_statistics(self) -> None:
        registry = build_sensor_registry(BUILDING, seed=8)
        preprocessor = SensorPreprocessor(BUILDING, registry, DetectionConfig())
        sensor_values = {sensor_id: [sensor.baseline for _ in range(3)] for sensor_id, sensor in registry.items()}
        temp_id, smoke_id = "sensor-temperature-room-203", "sensor-smoke-room-203"
        base = datetime.now(timezone.utc).timestamp() - 2
        last = None
        for tick in range(3):
            timestamp = datetime.fromtimestamp(base + tick, timezone.utc).isoformat()
            values = []
            for sensor_id, sensor in registry.items():
                value = sensor_values[sensor_id][tick]
                if sensor_id == temp_id: value = 22 + tick * 2
                if sensor_id == smoke_id: value = 2 + tick * 3
                reading = sensor.public("online") | {"currentReading": value, "timestamp": timestamp}
                values.append(reading)
            last = preprocessor.ingest(values)
        feature = last["locations"]["room-203"]
        self.assertAlmostEqual(feature["temperatureRate"], 2.0, places=4)
        self.assertAlmostEqual(feature["smokeRate"], 3.0, places=4)
        self.assertEqual(feature["reliableSensorCount"], 4)


class IncidentLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = IncidentManager(BUILDING["buildingId"], DetectionConfig(incident_recovery_persistence=3))
        self.event = DetectionEvent("potential_fire", "warning", BUILDING["buildingId"], ["floor-2"], ["room-203"],
                                    ["sensor-temperature-room-203", "sensor-smoke-room-203"], "Persistent corroborated evidence.", 32,
                                    datetime.now(timezone.utc).isoformat())

    def test_deduplication_escalation_acknowledgment_and_recovery(self) -> None:
        async def exercise() -> None:
            incidents, changes = await self.manager.apply([self.event], {"room-203": "good"}, self.event.timestamp)
            incident_id = incidents[0].incident_id
            self.assertEqual([change["action"] for change in changes], ["created"])
            incidents, changes = await self.manager.apply([self.event], {"room-203": "good"}, self.event.timestamp)
            self.assertEqual(len(incidents), 1)
            self.assertEqual(changes, [])
            stronger = replace(self.event, severity="high", score=68)
            incidents, changes = await self.manager.apply([stronger], {"room-203": "good"}, self.event.timestamp)
            self.assertEqual(incidents[0].severity, "high")
            self.assertTrue(any(change["action"] == "severity_changed" for change in changes))
            acknowledged = await self.manager.acknowledge(incident_id)
            self.assertEqual(acknowledged[0].status, "acknowledged")
            self.assertEqual(acknowledged[0].severity, "high")
            for _ in range(3):
                incidents, changes = await self.manager.apply([], {"room-203": "good"}, self.event.timestamp)
            self.assertEqual(incidents[0].status, "resolved")
            self.assertTrue(any(change["action"] == "resolved" for change in changes))
        asyncio.run(exercise())

    def test_data_outage_does_not_resolve_active_incident(self) -> None:
        async def exercise() -> None:
            incidents, _ = await self.manager.apply([self.event], {"room-203": "good"}, self.event.timestamp)
            for _ in range(8):
                incidents, _ = await self.manager.apply([], {"room-203": "unavailable"}, self.event.timestamp)
            self.assertEqual(incidents[0].status, "active")
        asyncio.run(exercise())

    def test_sqlite_persists_incidents_events_and_risk_history(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            storage = DetectionStorage(Path(directory) / "detection.sqlite3")
            storage.initialize()
            async def create(): return await self.manager.apply([self.event], {"room-203": "good"}, self.event.timestamp)
            incidents, changes = asyncio.run(create())
            item = incidents[0].to_dict()
            assessment = {"locationId": "room-203", "floorId": "floor-2", "riskLevel": "warning", "riskScore": 32,
                "potentialIncidentType": "potential_fire", "relevantSensorIds": item["supportingSensorIds"], "reasons": ["Persistent"],
                "dataQuality": "good", "timestamp": item["detectedAt"], "assessmentSource": "hybrid"}
            storage.persist_cycle([(item, self.event.correlation_key)], changes, [assessment], {"available": True}, {"room-203"}, item["detectedAt"])
            saved = storage.incident(item["incidentId"])
            self.assertEqual(saved["status"], "active")
            self.assertEqual(storage.list_incidents(active=True)[1], 1)
            self.assertEqual(storage.history(item["incidentId"])[0]["action"], "created")


class AnomalyModelTests(unittest.TestCase):
    def test_seeded_training_scores_and_reload(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "models.joblib"
            config = DetectionConfig(model_path=str(path), model_training_samples=300)
            first = IsolationForestModels(config)
            first.train()
            sample = [23, 0, 2, 0, 650, 23, 2]
            score = first.score_environment(sample)
            self.assertIsNotNone(score)
            self.assertFalse(score["isAnomaly"])
            first.load_or_train()
            second = IsolationForestModels(config)
            second.load_or_train()
            self.assertEqual(second.metadata["status"], "loaded")
            self.assertEqual(second.score_environment(sample)["isAnomaly"], score["isAnomaly"])

    def test_model_failure_has_rules_only_fallback(self) -> None:
        class BrokenModels(IsolationForestModels):
            def train(self): raise RuntimeError("synthetic training unavailable")
        with tempfile.TemporaryDirectory() as directory:
            model = BrokenModels(DetectionConfig(model_path=str(Path(directory) / "broken.joblib")))
            model.load_or_train()
            self.assertFalse(model.metadata["available"])
            self.assertEqual(model.metadata["status"], "fallback_rules_only")


class DetectionApiAndRuntimeTests(unittest.TestCase):
    def test_model_events_require_consecutive_anomaly_evidence(self) -> None:
        engine = SensorEngine(BUILDING, seed=12, interval=0.03)
        service = DetectionService(BUILDING, engine.sensors, config=DetectionConfig(model_training_samples=200))
        service.model.score_environment = lambda values: {"isAnomaly": True, "anomalyScore": 0.4, "featureGroup": "environment"}
        service.model.score_vibration = lambda values: {"isAnomaly": False, "anomalyScore": 0.0, "featureGroup": "vibration"}
        service.model.metadata = {"available": True, "status": "test"}
        first = service._assess_sync(engine.step())
        second = service._assess_sync(engine.step())
        third = service._assess_sync(engine.step())
        self.assertFalse([event for event in first["events"] if event.incident_type == "environmental_anomaly"])
        self.assertFalse([event for event in second["events"] if event.incident_type == "environmental_anomaly"])
        self.assertTrue([event for event in third["events"] if event.incident_type == "environmental_anomaly"])

    def test_simulation_scenario_name_is_not_read_by_detector(self) -> None:
        engine = SensorEngine(BUILDING, seed=11)
        service = DetectionService(BUILDING, engine.sensors, config=DetectionConfig(model_training_samples=200))
        engine.set_scenario("fire", location_id="room-203")
        readings = engine.step()
        normal_service = DetectionService(BUILDING, engine.sensors, config=DetectionConfig(model_training_samples=200))
        first = service._assess_sync(readings)
        second = normal_service._assess_sync(readings)
        self.assertEqual([event.correlation_key for event in first["events"]], [event.correlation_key for event in second["events"]])

    def test_service_start_stop_and_rest_validation(self) -> None:
        async def exercise() -> None:
            with tempfile.TemporaryDirectory() as directory:
                storage = DetectionStorage(Path(directory) / "app.sqlite3")
                config = DetectionConfig(model_path=str(Path(directory) / "models.joblib"), model_training_samples=200)
                engine = SensorEngine(BUILDING, seed=12, interval=0.03)
                service = DetectionService(BUILDING, engine.sensors, storage, config)
                engine.detection_service = service
                await engine.start()
                await asyncio.sleep(0.12)
                self.assertTrue(service.running)
                engine._task.cancel()
                try: await engine._task
                except asyncio.CancelledError: pass
                await engine.detection_service.process(engine.snapshot())
                self.assertGreater(service.sequence, 0)
                self.assertIsNotNone(service.current["building"])
                self.assertEqual(service.status()["status"], "running")
                router = create_detection_router(service)
                endpoints = {route.path: route.endpoint for route in router.routes if isinstance(route, APIRoute)}
                self.assertIn((await endpoints["/api/detection/status"]())["status"], {"running", "starting"})
                self.assertEqual((await endpoints["/api/risk/locations"](floor_id="floor-2", risk_level=None, limit=100))["count"], 7)
                with self.assertRaises(HTTPException) as error:
                    await endpoints["/api/risk/locations"](floor_id="bad-floor", risk_level=None, limit=100)
                self.assertEqual(error.exception.status_code, 404)
                with self.assertRaises(HTTPException) as error:
                    await endpoints["/api/incidents/{incident_id}"]("missing")
                self.assertEqual(error.exception.status_code, 404)
                await engine.stop()
                self.assertFalse(service.running)
        asyncio.run(exercise())

    def test_incident_websocket_queue_drops_old_messages(self) -> None:
        async def exercise() -> None:
            hub = IncidentWebSocketHub(queue_size=1)
            queue = await hub.subscribe()
            await hub.publish({"sequence": 1})
            await hub.publish({"sequence": 2})
            self.assertEqual((await queue.get())["sequence"], 2)
            await hub.unsubscribe(queue)
            self.assertEqual(len(hub.clients), 0)
        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main()


