from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import random


@dataclass(slots=True)
class SensorState:
    sensor_id: str
    sensor_type: str
    name: str
    building_id: str
    floor_id: str
    floor_name: str
    room_id: str | None
    associated_element_id: str
    location_name: str
    coordinates: dict[str, float]
    unit: str
    baseline: float
    current_value: float
    last_successful_reading: str
    capacity: int | None = None
    force_offline: bool = False

    def public(self, status: str) -> dict[str, Any]:
        return {
            "sensorId": self.sensor_id,
            "type": self.sensor_type,
            "name": self.name,
            "buildingId": self.building_id,
            "floorId": self.floor_id,
            "floorName": self.floor_name,
            "roomId": self.room_id,
            "associatedElementId": self.associated_element_id,
            "locationName": self.location_name,
            "coordinates": self.coordinates,
            "unit": self.unit,
            "capacity": self.capacity,
            "currentReading": self.current_value if status == "online" else None,
            "lastKnownReading": self.current_value,
            "timestamp": self.last_successful_reading,
            "status": status,
            "dataSource": "simulated",
        }


SENSOR_SPECS: dict[str, tuple[str, tuple[float, float]]] = {
    "temperature": ("°C", (20.0, 26.0)),
    "smoke": ("simulated index", (0.0, 5.0)),
    "vibration": ("g", (0.001, 0.01)),
    "air_quality": ("ppm CO2", (400.0, 900.0)),
    "occupancy": ("people", (0.0, 0.0)),
}


def _new_sensor(
    *, rng: random.Random, building_id: str, floor: dict[str, Any], sensor_id: str,
    sensor_type: str, name: str, coordinates: dict[str, float], room_id: str | None,
    element_id: str, location_name: str, capacity: int | None = None,
) -> SensorState:
    unit, (low, high) = SENSOR_SPECS[sensor_type]
    value = rng.uniform(low, high) if sensor_type != "occupancy" else 0
    if sensor_type == "occupancy":
        value = float(rng.randint(0, capacity or 1))
    return SensorState(
        sensor_id=sensor_id, sensor_type=sensor_type, name=name, building_id=building_id,
        floor_id=floor["id"], floor_name=floor["name"], room_id=room_id,
        associated_element_id=element_id, location_name=location_name,
        coordinates={key: round(float(coordinates[key]), 3) for key in ("x", "y", "z")},
        unit=unit, baseline=value, current_value=value,
        last_successful_reading=datetime.now(timezone.utc).isoformat(), capacity=capacity,
    )


def build_sensor_registry(building: dict[str, Any], seed: int | None = None) -> dict[str, SensorState]:
    """Place classroom and common-area sensors from the canonical building geometry."""
    rng = random.Random(seed)
    registry: dict[str, SensorState] = {}
    building_id = building["buildingId"]

    for floor in building["floors"]:
        elevation = float(floor["elevation"])
        for room in floor["rooms"]:
            room_id = room["id"]
            x, z = float(room["position"]["x"]), float(room["position"]["z"])
            width, depth = float(room["dimensions"]["width"]), float(room["dimensions"]["depth"])
            # Demo capacity is estimated from floor area (2 m²/person) and stored per occupancy sensor.
            capacity = int(room.get("capacity") or max(1, (width * depth) // 2))
            offsets = {
                "temperature": (-0.32, -0.28), "smoke": (0.32, -0.28),
                "air_quality": (-0.32, 0.28), "occupancy": (0.32, 0.28),
            }
            names = {
                "temperature": "Temperature", "smoke": "Smoke index",
                "air_quality": "CO2 air quality", "occupancy": "Occupancy",
            }
            for sensor_type, (dx, dz) in offsets.items():
                sensor_id = f"sensor-{sensor_type}-{room_id}"
                sensor = _new_sensor(
                    rng=rng, building_id=building_id, floor=floor, sensor_id=sensor_id,
                    sensor_type=sensor_type, name=f"{names[sensor_type]} · Room {room['number']}",
                    coordinates={"x": x + dx, "y": elevation + 2.7, "z": z + dz},
                    room_id=room_id, element_id=room_id, location_name=f"Room {room['number']}",
                    capacity=capacity if sensor_type == "occupancy" else None,
                )
                registry[sensor_id] = sensor

        corridor = floor["corridor"]
        center_z = float(corridor["z"]) + float(corridor["depth"]) / 2
        for sensor_type in ("temperature", "smoke"):
            for index, fraction in enumerate((0.25, 0.75), start=1):
                sensor_id = f"sensor-{sensor_type}-{floor['id']}-corridor-{index}"
                registry[sensor_id] = _new_sensor(
                    rng=rng, building_id=building_id, floor=floor, sensor_id=sensor_id,
                    sensor_type=sensor_type,
                    name=f"{'Temperature' if sensor_type == 'temperature' else 'Smoke index'} · {floor['name']} corridor {index}",
                    coordinates={"x": float(corridor["x"]) + float(corridor["width"]) * fraction,
                                 "y": elevation + 2.7, "z": center_z},
                    room_id=None, element_id=corridor["id"], location_name=f"{floor['name']} corridor",
                )

        structural_points = [
            (stair["id"], stair["name"], stair["position"])
            for stair in building.get("stairs", [])
        ]
        if len(structural_points) < 2:
            elevator = building["elevator"]
            structural_points.append((elevator["id"], elevator["name"], elevator["position"]))
        while len(structural_points) < 2:
            structural_points.append((corridor["id"], f"{floor['name']} corridor structure", {"x": corridor["x"], "z": center_z}))
        for index, (element_id, element_name, position) in enumerate(structural_points[:2], start=1):
            sensor_id = f"sensor-vibration-{floor['id']}-{index}"
            registry[sensor_id] = _new_sensor(
                rng=rng, building_id=building_id, floor=floor, sensor_id=sensor_id,
                sensor_type="vibration", name=f"Vibration · {element_name}",
                coordinates={"x": position["x"], "y": elevation + 2.7, "z": position["z"]},
                room_id=None, element_id=element_id, location_name=element_name,
            )

    return registry
