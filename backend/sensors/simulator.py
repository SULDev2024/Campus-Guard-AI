from __future__ import annotations

import asyncio
import math
import os
import random
from datetime import datetime, timezone

from .registry import SensorState, build_sensor_registry
from .storage import SensorStorage
from .websocket import SensorWebSocketHub


class SensorEngine:
    def __init__(self, building: dict, storage: SensorStorage | None = None, interval: float | None = None, seed: int | None = None) -> None:
        self.building = building
        self.sensors: dict[str, SensorState] = build_sensor_registry(building, seed)
        self.storage = storage or SensorStorage()
        self.interval = interval or float(os.getenv("CAMPUSGUARD_SENSOR_INTERVAL", "1"))
        self.rng = random.Random(seed)
        for sensor in self.sensors.values():
            if sensor.sensor_type == "occupancy":
                sensor.baseline = self._normal_baseline(sensor.sensor_type, sensor.capacity)
                sensor.current_value = sensor.baseline
        self.hub = SensorWebSocketHub()
        self.scenario = "normal"
        self.scenario_target: str | None = None
        self.scenario_location_id: str | None = None
        self.scenario_started: str | None = None
        self.tick_count = 0
        self.quake_amplitude = 0.0
        self._task: asyncio.Task | None = None
        self._running = False
        self.detection_service = None

    @staticmethod
    def timestamp() -> str:
        return datetime.now(timezone.utc).isoformat()

    async def start(self) -> None:
        if self._running:
            return
        await asyncio.to_thread(self.storage.initialize)
        if self.detection_service is not None:
            await self.detection_service.start()
        self._running = True
        self._task = asyncio.create_task(self._loop(), name="campusguard-sensor-simulation")

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        if self.detection_service is not None:
            await self.detection_service.stop()

    def status(self, sensor: SensorState) -> str:
        if sensor.force_offline:
            return "offline"
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(sensor.last_successful_reading)).total_seconds()
        return "stale" if age > max(3.0, self.interval * 3) else "online"

    def snapshot(self) -> list[dict]:
        return [sensor.public(self.status(sensor)) for sensor in self.sensors.values()]

    def snapshot_message(self) -> dict:
        return {"type": "snapshot", "timestamp": self.timestamp(), "sequence": self.tick_count,
                "scenario": self.scenario, "scenarioTarget": self.scenario_location_id or self.scenario_target,
                "scenarioStartedAt": self.scenario_started, "sensors": self.snapshot()}

    def simulation_status(self) -> dict:
        return {"scenario": self.scenario, "target": self.scenario_location_id or self.scenario_target, "startedAt": self.scenario_started,
                "running": self._running, "sensorCount": len(self.sensors), "dataSource": "simulated"}

    def set_scenario(self, scenario: str, location_id: str | None = None, sensor_id: str | None = None, target_sensor_id: str | None = None) -> dict:
        self.scenario = scenario
        self.scenario_location_id = location_id if scenario == "fire" else None
        self.scenario_target = target_sensor_id if scenario == "fire" else sensor_id if scenario == "sensor_failure" else None
        self.scenario_started = self.timestamp() if scenario != "normal" else None
        if scenario == "fire" and not target_sensor_id and location_id:
            self.scenario_target = next((s.sensor_id for s in self.sensors.values()
                                         if s.associated_element_id == location_id and s.sensor_type == "smoke"), None)
        if scenario == "earthquake":
            self.quake_amplitude = 0.0
        for sensor in self.sensors.values():
            sensor.force_offline = scenario == "sensor_failure" and sensor.sensor_id == sensor_id
            # Preserve the normal baseline: scenario changes must not create artificial
            # environmental jumps at unrelated locations.
        return self.simulation_status()

    def _normal_baseline(self, kind: str, capacity: int | None) -> float:
        if kind == "temperature": return self.rng.uniform(20, 26)
        if kind == "smoke": return self.rng.uniform(0, 5)
        if kind == "vibration": return self.rng.uniform(0.001, 0.01)
        if kind == "air_quality": return self.rng.uniform(400, 900)
        return float(round((capacity or 1) * self.rng.uniform(0.2, 0.75)))

    def _fire_intensity(self) -> float:
        if not self.scenario_started: return 0
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(self.scenario_started)).total_seconds()
        return min(1.0, age / 35)

    def step(self) -> list[dict]:
        self.tick_count += 1
        if self.scenario == "earthquake":
            self.quake_amplitude = min(0.45, self.quake_amplitude + 0.06)
        else:
            self.quake_amplitude *= 0.78
        fire = self._fire_intensity()
        target_sensor = self.sensors.get(self.scenario_target or "")
        for sensor in self.sensors.values():
            if sensor.force_offline:
                continue
            baseline = sensor.baseline
            target_distance = math.inf
            if target_sensor and sensor.floor_id == target_sensor.floor_id:
                target_distance = math.hypot(sensor.coordinates["x"] - target_sensor.coordinates["x"], sensor.coordinates["z"] - target_sensor.coordinates["z"])
            spread = math.exp(-target_distance / 10) if math.isfinite(target_distance) else 0
            if self.scenario == "fire" and sensor.sensor_type in {"temperature", "smoke"} and spread > 0.002:
                rise = fire * spread
                baseline += rise * (75 if sensor.sensor_type == "temperature" else 90)
            if sensor.sensor_type == "temperature": value = max(18, min(120, baseline + self.rng.uniform(-0.3, 0.3)))
            elif sensor.sensor_type == "smoke": value = max(0, min(100, baseline + self.rng.uniform(-0.4, 0.4)))
            elif sensor.sensor_type == "vibration":
                if self.scenario == "earthquake":
                    value = min(0.6, sensor.baseline + self.quake_amplitude + self.rng.uniform(-0.04, 0.04))
                else: value = max(0, baseline + self.quake_amplitude + self.rng.uniform(-0.04 if self.quake_amplitude else -0.001, 0.04 if self.quake_amplitude else 0.001))
            elif sensor.sensor_type == "air_quality": value = max(350, min(5000, baseline + self.rng.uniform(-12, 12)))
            else: value = float(max(0, min(sensor.capacity or 1, round(baseline + self.rng.choice((-1, 0, 0, 1))))))
            sensor.current_value = round(value, 2)
            sensor.last_successful_reading = self.timestamp()
        readings = self.snapshot()
        return readings

    async def _loop(self) -> None:
        last_prune = 0
        while True:
            readings = self.step()
            if self.detection_service is not None:
                await self.detection_service.process(readings)
            message = {"type": "readings", "timestamp": self.timestamp(), "sequence": self.tick_count,
                       "scenario": self.scenario, "scenarioTarget": self.scenario_location_id or self.scenario_target,
                       "scenarioStartedAt": self.scenario_started, "readings": readings}
            await self.hub.publish(message)
            await asyncio.to_thread(self.storage.insert_batch, readings, self.scenario)
            if self.tick_count - last_prune >= 300:
                await asyncio.to_thread(self.storage.prune)
                last_prune = self.tick_count
            await asyncio.sleep(self.interval)
