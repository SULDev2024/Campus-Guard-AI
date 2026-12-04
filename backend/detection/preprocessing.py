from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timezone
import math
from typing import Any

from .config import DetectionConfig


def _parse_timestamp(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


class SensorPreprocessor:
    """Validates telemetry and keeps bounded per-sensor rolling observations."""

    def __init__(self, building: dict[str, Any], registry: dict[str, Any], config: DetectionConfig) -> None:
        self.building = building
        self.registry = registry
        self.config = config
        self.samples: dict[str, deque[dict[str, Any]]] = defaultdict(lambda: deque(maxlen=config.rolling_window))
        self.health: dict[str, dict[str, Any]] = {}
        self.locations: dict[str, dict[str, Any]] = {}
        self.floor_locations: dict[str, list[str]] = defaultdict(list)
        for floor in building["floors"]:
            for room in floor["rooms"]:
                self.locations[room["id"]] = {"floorId": floor["id"], "label": f"Room {room['number']}", "kind": "room", "capacity": self._room_capacity(room)}
                self.floor_locations[floor["id"]].append(room["id"])
            corridor = floor["corridor"]
            self.locations[corridor["id"]] = {"floorId": floor["id"], "label": f"{floor['name']} corridor", "kind": "corridor", "capacity": None}
            self.floor_locations[floor["id"]].append(corridor["id"])

    @staticmethod
    def _room_capacity(room: dict[str, Any]) -> int:
        dimensions = room["dimensions"]
        return int(room.get("capacity") or max(1, (dimensions["width"] * dimensions["depth"]) // 2))

    def ingest(self, readings: list[dict[str, Any]]) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        seen: set[str] = set()
        invalid: list[dict[str, Any]] = []
        for reading in readings:
            sensor_id = str(reading.get("sensorId", ""))
            sensor = self.registry.get(sensor_id)
            seen.add(sensor_id)
            if sensor is None:
                invalid.append({"sensorId": sensor_id, "reason": "unknown sensor"})
                continue
            status = reading.get("status")
            value = reading.get("currentReading")
            timestamp = _parse_timestamp(reading.get("timestamp"))
            reason = None
            if status != "online":
                reason = status if status in {"offline", "stale"} else "unavailable"
            elif value is None:
                reason = "missing reading"
            elif isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(float(value)):
                reason = "invalid numeric reading"
            elif timestamp is None:
                reason = "invalid timestamp"
            elif (now - timestamp).total_seconds() > self.config.stale_after_seconds:
                reason = "stale"
            elif (timestamp - now).total_seconds() > 30:
                reason = "future timestamp"
            elif not self._valid_range(sensor.sensor_type, float(value), sensor.capacity):
                reason = "out of valid range"

            self.health[sensor_id] = {"sensorId": sensor_id, "status": "online" if reason is None else reason,
                                      "reason": reason, "roomId": sensor.room_id,
                                      "locationId": sensor.room_id or sensor.associated_element_id,
                                      "floorId": sensor.floor_id, "sensorType": sensor.sensor_type,
                                      "lastKnownReading": sensor.current_value,
                                      "timestamp": reading.get("timestamp")}
            if reason:
                invalid.append(self.health[sensor_id])
                continue
            observation = {"value": float(value), "timestamp": timestamp.timestamp()}
            self.samples[sensor_id].append(observation)

        # A missing payload is data-quality loss, never an implicit zero reading.
        for sensor_id, sensor in self.registry.items():
            if sensor_id not in seen:
                item = {"sensorId": sensor_id, "status": "missing", "reason": "not present in update",
                        "roomId": sensor.room_id, "locationId": sensor.room_id or sensor.associated_element_id,
                        "floorId": sensor.floor_id, "sensorType": sensor.sensor_type,
                        "lastKnownReading": sensor.current_value, "timestamp": sensor.last_successful_reading}
                self.health[sensor_id] = item
                invalid.append(item)
        return {"locations": self._location_features(), "floors": self._floor_features(),
                "invalidSensors": invalid, "health": self.health.copy(), "timestamp": now.isoformat()}

    @staticmethod
    def _valid_range(kind: str, value: float, capacity: int | None) -> bool:
        bounds = {"temperature": (-40, 150), "smoke": (0, 100), "vibration": (0, 5),
                  "air_quality": (250, 10000), "occupancy": (0, capacity or 1000)}[kind]
        return bounds[0] <= value <= bounds[1] and (kind != "occupancy" or value.is_integer())

    def _sensor_stats(self, sensor_id: str) -> dict[str, Any] | None:
        values = list(self.samples.get(sensor_id, ()))
        if not values:
            return None
        recent = values[-min(5, len(values)):]
        elapsed = values[-1]["timestamp"] - values[-2]["timestamp"] if len(values) > 1 else 0
        rate = (values[-1]["value"] - values[-2]["value"]) / elapsed if elapsed > 0 else 0.0
        recent_values = [item["value"] for item in recent]
        all_values = [item["value"] for item in values]
        return {"value": values[-1]["value"], "rate": rate, "average": sum(recent_values) / len(recent_values),
                "minimum": min(all_values), "maximum": max(all_values), "samples": len(values),
                "variability": (max(recent_values) - min(recent_values)) if len(recent_values) > 1 else 0.0}

    def _location_features(self) -> dict[str, dict[str, Any]]:
        output: dict[str, dict[str, Any]] = {}
        for location_id, metadata in self.locations.items():
            sensors = [sensor for sensor in self.registry.values()
                       if (sensor.room_id == location_id if metadata["kind"] == "room" else sensor.associated_element_id == location_id)
                       and sensor.sensor_type != "vibration"]
            by_type: dict[str, list[tuple[Any, dict[str, Any]]]] = defaultdict(list)
            for sensor in sensors:
                stats = self._sensor_stats(sensor.sensor_id)
                if stats is not None:
                    by_type[sensor.sensor_type].append((sensor, stats))
            expected = len(sensors)
            reliable = sum(len(items) for items in by_type.values())
            def average(kind: str, key: str = "value") -> float | None:
                pairs = by_type.get(kind, [])
                return sum(item[key] for _, item in pairs) / len(pairs) if pairs else None
            def extrema(kind: str, key: str) -> float | None:
                values = [item[key] for _, item in by_type.get(kind, [])]
                return (min(values) if key == "minimum" else max(values)) if values else None
            sensor_ids = [sensor.sensor_id for sensor in sensors if sensor.sensor_id in self.samples and self.samples[sensor.sensor_id]]
            output[location_id] = {
                "locationId": location_id, "floorId": metadata["floorId"], "label": metadata["label"],
                "kind": metadata["kind"], "capacity": metadata["capacity"], "expectedSensorCount": expected,
                "reliableSensorCount": reliable, "sensorIds": sensor_ids,
                "dataQuality": "unavailable" if reliable == 0 else "good" if reliable == expected else "degraded",
                "temperature": average("temperature"), "temperatureRate": average("temperature", "rate"),
                "temperatureAverage": average("temperature", "average"),
                "temperatureMinimum": extrema("temperature", "minimum"), "temperatureMaximum": extrema("temperature", "maximum"),
                "smoke": average("smoke"), "smokeRate": average("smoke", "rate"), "smokeAverage": average("smoke", "average"),
                "smokeMinimum": extrema("smoke", "minimum"), "smokeMaximum": extrema("smoke", "maximum"),
                "co2": average("air_quality"), "occupancy": average("occupancy"),
            }
        return output

    def _floor_features(self) -> dict[str, dict[str, Any]]:
        output = {}
        for floor_id in (floor["id"] for floor in self.building["floors"]):
            sensors = [sensor for sensor in self.registry.values() if sensor.floor_id == floor_id and sensor.sensor_type == "vibration"]
            stats = [(sensor, self._sensor_stats(sensor.sensor_id)) for sensor in sensors]
            available = [(sensor, data) for sensor, data in stats if data is not None]
            values = [data["value"] for _, data in available]
            output[floor_id] = {"floorId": floor_id, "sensorIds": [s.sensor_id for s, _ in available],
                                "values": values, "mean": sum(values) / len(values) if values else None,
                                "peak": max(values) if values else None,
                                "variability": sum(d["variability"] for _, d in available) / len(available) if available else None,
                                "dataQuality": "unavailable" if not available else "good" if len(available) == len(sensors) else "degraded",
                                "expectedSensorCount": len(sensors), "reliableSensorCount": len(available)}
        return output
