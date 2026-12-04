from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.routing import APIRoute

from sensors.routes import create_sensor_router
from sensors.simulator import SensorEngine
from sensors.storage import SensorStorage
from sensors.websocket import SensorWebSocketHub


BUILDING = json.loads((Path(__file__).resolve().parents[2] / "frontend" / "src" / "data" / "building.json").read_text(encoding="utf-8"))


class SensorRegistryTests(unittest.TestCase):
    def test_registry_has_expected_sensor_mix(self) -> None:
        engine = SensorEngine(BUILDING, seed=2)
        sensors = list(engine.sensors.values())
        self.assertEqual(len(sensors), 90)
        self.assertEqual(sum(s.sensor_type == "temperature" for s in sensors), 24)
        self.assertEqual(sum(s.sensor_type == "smoke" for s in sensors), 24)
        self.assertEqual(sum(s.sensor_type == "vibration" for s in sensors), 6)
        self.assertEqual(sum(s.sensor_type == "air_quality" for s in sensors), 18)
        self.assertEqual(sum(s.sensor_type == "occupancy" for s in sensors), 18)
        self.assertEqual(len({s.sensor_id for s in sensors}), 90)
        rooms = {room["id"] for floor in BUILDING["floors"] for room in floor["rooms"]}
        floor_ids = {floor["id"] for floor in BUILDING["floors"]}
        self.assertTrue(all(sensor.floor_id in floor_ids for sensor in sensors))
        self.assertTrue(all(sensor.room_id in rooms for sensor in sensors if sensor.room_id))

    def test_occupancy_is_bounded_and_integer_valued(self) -> None:
        engine = SensorEngine(BUILDING, seed=5)
        engine.step()
        for sensor in engine.sensors.values():
            if sensor.sensor_type == "occupancy":
                self.assertGreaterEqual(sensor.current_value, 0)
                self.assertLessEqual(sensor.current_value, sensor.capacity)
                self.assertEqual(sensor.current_value, round(sensor.current_value))

    def test_normal_occupancy_baselines_leave_headroom(self) -> None:
        engine = SensorEngine(BUILDING, seed=642)
        for sensor in engine.sensors.values():
            if sensor.sensor_type == "occupancy":
                self.assertLess(sensor.baseline, sensor.capacity * 0.95)


class SensorStorageTests(unittest.TestCase):
    def test_history_and_retention_pruning(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            storage = SensorStorage(Path(directory) / "history.sqlite3", retention_hours=24)
            storage.initialize()
            timestamp = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()
            storage.insert_batch([{"sensorId": "s1", "type": "smoke", "lastKnownReading": 1.5,
                                   "unit": "index", "timestamp": timestamp, "status": "online"}], "normal")
            self.assertEqual(len(storage.history("s1")), 1)
            self.assertEqual(storage.prune(), 0)
            storage.insert_batch([{"sensorId": "s1", "type": "smoke", "lastKnownReading": 1.5,
                                   "unit": "index", "timestamp": "2000-01-01T00:00:00+00:00", "status": "online"}], "normal")
            self.assertEqual(storage.prune(), 1)


class SensorHubTests(unittest.TestCase):
    def test_slow_clients_receive_latest_bounded_update(self) -> None:
        async def exercise() -> None:
            hub = SensorWebSocketHub(queue_size=1)
            queue = await hub.subscribe()
            await hub.publish({"sequence": 1})
            await hub.publish({"sequence": 2})
            self.assertEqual(queue.qsize(), 1)
            self.assertEqual((await queue.get())["sequence"], 2)
        asyncio.run(exercise())


class ScenarioTests(unittest.TestCase):
    def test_fire_targets_selected_location_and_quake_recovers(self) -> None:
        engine = SensorEngine(BUILDING, seed=9)
        target = engine.sensors["sensor-smoke-room-203"]
        nearby = engine.sensors["sensor-smoke-room-202"]
        far = engine.sensors["sensor-smoke-room-306"]
        before_target, before_nearby, before_far = target.current_value, nearby.current_value, far.current_value
        engine.set_scenario("fire", "room-203", target_sensor_id=target.sensor_id)
        engine.scenario_started = (datetime.now(timezone.utc) - timedelta(seconds=35)).isoformat()
        engine.step()
        self.assertGreater(target.current_value, before_target + 50)
        self.assertGreater(nearby.current_value, before_nearby)
        self.assertLess(abs(far.current_value - before_far), 1)

        engine.set_scenario("earthquake")
        for _ in range(8): engine.step()
        quake_values = [s.current_value for s in engine.sensors.values() if s.sensor_type == "vibration"]
        self.assertTrue(all(value > 0.15 for value in quake_values))
        engine.set_scenario("normal")
        high = max(s.current_value for s in engine.sensors.values() if s.sensor_type == "vibration")
        for _ in range(24): engine.step()
        recovered = max(s.current_value for s in engine.sensors.values() if s.sensor_type == "vibration")
        self.assertLess(recovered, high)

    def test_offline_and_stale_sensors_do_not_report_current_reading(self) -> None:
        engine = SensorEngine(BUILDING, seed=10)
        sensor = engine.sensors["sensor-smoke-room-203"]
        sensor.force_offline = True
        self.assertIsNone(sensor.public(engine.status(sensor))["currentReading"])
        sensor.force_offline = False
        sensor.last_successful_reading = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
        self.assertEqual(engine.status(sensor), "stale")
        self.assertIsNone(sensor.public(engine.status(sensor))["currentReading"])

    def test_shared_loop_starts_and_stops_cleanly(self) -> None:
        async def exercise() -> None:
            with tempfile.TemporaryDirectory() as directory:
                engine = SensorEngine(BUILDING, storage=SensorStorage(Path(directory) / "db.sqlite3"), interval=0.02, seed=11)
                await engine.start()
                await asyncio.sleep(0.06)
                self.assertTrue(engine._running)
                await engine.stop()
                self.assertFalse(engine._running)
                self.assertIsNone(engine._task)
        asyncio.run(exercise())


class SensorApiTests(unittest.TestCase):
    def test_list_room_failure_and_reset(self) -> None:
        engine = SensorEngine(BUILDING, storage=SensorStorage(Path(tempfile.gettempdir()) / "campusguard-test-unused.sqlite3"), seed=3)
        app = FastAPI()
        app.include_router(create_sensor_router(engine))
        handlers = {}
        def collect(routes):
            for route in routes:
                if isinstance(route, APIRoute):
                    handlers[route.path] = route.endpoint
                elif hasattr(route, "routes"):
                    collect(route.routes)
        collect(app.routes)
        for route in app.routes:
            if hasattr(route, "effective_candidates"):
                for context in route.effective_candidates():
                    handlers[context.path] = context.endpoint

        async def invoke():
            listing = await handlers["/api/sensors"]()
            self.assertEqual(listing["count"], 90)
            self.assertEqual((await handlers["/api/sensors/room/{room_id}"](room_id="room-101"))["count"], 4)
            from sensors.models import ScenarioRequest
            await handlers["/api/simulation/scenario"](ScenarioRequest(scenario="sensor_failure", sensor_id="sensor-smoke-room-101"))
            self.assertEqual((await handlers["/api/sensors/{sensor_id}"](sensor_id="sensor-smoke-room-101"))["status"], "offline")
            await handlers["/api/simulation/reset"]()
            self.assertEqual((await handlers["/api/sensors/{sensor_id}"](sensor_id="sensor-smoke-room-101"))["status"], "online")
            from fastapi import HTTPException
            with self.assertRaises(HTTPException) as error:
                await handlers["/api/simulation/scenario"](ScenarioRequest(scenario="fire", location_id="bad-room"))
            self.assertEqual(error.exception.status_code, 404)

        asyncio.run(invoke())


if __name__ == "__main__":
    unittest.main()
