from __future__ import annotations

from collections import defaultdict
from typing import Any

from .config import DetectionConfig
from .models import DetectionEvent


class RuleDetector:
    """Configurable synthetic thresholds with tick persistence and no scenario inputs."""

    def __init__(self, building: dict[str, Any], config: DetectionConfig) -> None:
        self.building = building
        self.config = config
        self.counters: dict[str, int] = defaultdict(int)

    def _persist(self, key: str, condition: bool) -> int:
        self.counters[key] = min(self.counters[key] + 1, 100) if condition else 0
        return self.counters[key]

    def analyze(self, processed: dict[str, Any]) -> tuple[list[DetectionEvent], dict[str, dict[str, Any]]]:
        now = processed["timestamp"]
        events: list[DetectionEvent] = []
        location_state: dict[str, dict[str, Any]] = {}
        for location_id, feature in processed["locations"].items():
            if feature["dataQuality"] == "unavailable":
                location_state[location_id] = {"riskLevel": "unknown", "riskScore": 0, "type": None, "reasons": ["Sensor data is unavailable; current conditions cannot be assessed."], "sensorIds": [], "dataQuality": "unavailable"}
                continue
            temp, smoke = feature["temperature"], feature["smoke"]
            temp_rate, smoke_rate = feature["temperatureRate"], feature["smokeRate"]
            fire_observed = any(value is not None for value in (temp, smoke))
            warning_signal = fire_observed and (
                (temp is not None and temp >= self.config.fire_warning_temperature_c)
                or (smoke is not None and smoke >= self.config.fire_warning_smoke_index)
                or (temp_rate is not None and temp_rate >= self.config.fire_warning_temperature_rate_c_per_second)
                or (smoke_rate is not None and smoke_rate >= self.config.fire_warning_smoke_rate_per_second)
            )
            corroborated = (temp is not None and smoke is not None and temp >= self.config.fire_high_temperature_c and smoke >= self.config.fire_high_smoke_index)
            high_signal = corroborated
            critical_signal = temp is not None and smoke is not None and temp >= self.config.fire_critical_temperature_c and smoke >= self.config.fire_critical_smoke_index
            warn_count = self._persist(f"fire-warning:{location_id}", warning_signal)
            high_count = self._persist(f"fire-high:{location_id}", high_signal)
            critical_count = self._persist(f"fire-critical:{location_id}", critical_signal)
            risk = "normal"
            risk_score = 0
            reasons: list[str] = []
            if critical_count >= self.config.fire_critical_persistence:
                risk, risk_score = "critical", 92
                reasons.append("Temperature and smoke readings remain strongly elevated across consecutive observations.")
            elif high_count >= self.config.fire_high_persistence:
                risk, risk_score = "high", 68
                reasons.append("Elevated temperature and smoke have persisted together for several observations.")
            elif warn_count >= self.config.fire_warning_persistence:
                risk, risk_score = "warning", 32
                if temp is not None and temp_rate is not None and temp_rate >= self.config.fire_warning_temperature_rate_c_per_second and (smoke is None or smoke < self.config.fire_warning_smoke_index):
                    reasons.append("Temperature is rising unusually quickly without strong smoke corroboration.")
                else:
                    reasons.append("Temperature or smoke readings have remained elevated for consecutive observations.")
            if risk != "normal":
                events.append(DetectionEvent("potential_fire", risk, self.building["buildingId"], [feature["floorId"]], [location_id], feature["sensorIds"], reasons[0], risk_score, now, feature["dataQuality"]))

            co2 = feature["co2"]
            co2_high_count = self._persist(f"co2:{location_id}", co2 is not None and co2 >= self.config.co2_warning_ppm)
            if co2_high_count >= self.config.co2_persistence:
                co2_level = "high" if co2 is not None and co2 >= self.config.co2_high_ppm else "warning"
                co2_score = 58 if co2_level == "high" else 30
                events.append(DetectionEvent("air_quality_anomaly", co2_level, self.building["buildingId"], [feature["floorId"]], [location_id], feature["sensorIds"], f"CO2 readings have remained unusually high at {co2:.0f} ppm.", co2_score, now, feature["dataQuality"]))

            capacity, occupancy = feature["capacity"], feature["occupancy"]
            full_count = self._persist(f"occupancy:{location_id}", capacity is not None and occupancy is not None and occupancy >= capacity * self.config.occupancy_near_capacity_fraction)
            if full_count >= self.config.occupancy_persistence:
                events.append(DetectionEvent("occupancy_anomaly", "warning", self.building["buildingId"], [feature["floorId"]], [location_id], feature["sensorIds"], "Simulated occupancy has remained close to the configured room capacity.", 28, now, feature["dataQuality"]))
            location_state[location_id] = {"riskLevel": risk, "riskScore": risk_score, "type": "potential_fire" if risk != "normal" else None,
                                           "reasons": reasons, "sensorIds": feature["sensorIds"], "dataQuality": feature["dataQuality"]}

        shaking_events, floor_shaking = self._analyze_shaking(processed["floors"], now)
        events.extend(shaking_events)
        for item in processed["invalidSensors"]:
            if item.get("status") in {"offline", "stale", "missing", "invalid numeric reading", "invalid timestamp", "out of valid range", "future timestamp", "missing reading", "unavailable"}:
                events.append(DetectionEvent("sensor_failure", "warning", self.building["buildingId"], [item["floorId"]], [item.get("locationId") or item["sensorId"]], [item["sensorId"]], f"Sensor data is {item.get('status')}; its last reading is not treated as current.", 25, now, "degraded"))
        return events, {"locations": location_state, "shakingFloors": floor_shaking}

    def _analyze_shaking(self, floors: dict[str, dict[str, Any]], timestamp: str) -> tuple[list[DetectionEvent], dict[str, dict[str, Any]]]:
        active_floors = [floor_id for floor_id, values in floors.items()
                         if values["mean"] is not None and sum(value >= self.config.shaking_sensor_threshold_g for value in values["values"]) > 0]
        elevated_sensor_ids = [sensor_id for values in floors.values() for sensor_id, value in zip(values["sensorIds"], values["values"])
                               if value >= self.config.shaking_sensor_threshold_g]
        coordinated = len(elevated_sensor_ids) >= self.config.shaking_min_sensors and len(active_floors) >= self.config.shaking_min_floors
        mean_accel = sum(value for values in floors.values() for value in values["values"]) / max(1, sum(len(values["values"]) for values in floors.values()))
        high = coordinated and mean_accel >= self.config.shaking_high_threshold_g
        critical = coordinated and mean_accel >= self.config.shaking_critical_threshold_g and len(active_floors) >= len(floors)
        warn_count = self._persist("shaking-warning", coordinated)
        high_count = self._persist("shaking-high", high)
        critical_count = self._persist("shaking-critical", critical)
        state = {floor_id: {"active": floor_id in active_floors, "dataQuality": values["dataQuality"], "sensorIds": values["sensorIds"]}
                 for floor_id, values in floors.items()}
        if critical_count >= self.config.shaking_critical_persistence:
            level, score = "critical", 90
        elif high_count >= self.config.shaking_high_persistence:
            level, score = "high", 65
        elif warn_count >= self.config.shaking_warning_persistence:
            level, score = "warning", 35
        else:
            return [], state
        event = DetectionEvent("abnormal_shaking", level, self.building["buildingId"], active_floors, [], elevated_sensor_ids,
                               "Multiple vibration sensors on different floors report sustained elevated dynamic acceleration.", score, timestamp,
                               "good" if all(v["dataQuality"] == "good" for v in floors.values()) else "degraded")
        return [event], state
