from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator


SensorType = Literal["temperature", "smoke", "vibration", "air_quality", "occupancy"]
ScenarioType = Literal["normal", "fire", "earthquake", "sensor_failure"]


class ScenarioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario: ScenarioType
    location_id: str | None = None
    sensor_id: str | None = None

    @model_validator(mode="after")
    def check_target(self) -> "ScenarioRequest":
        if self.scenario == "fire" and not self.location_id:
            raise ValueError("location_id is required for a fire simulation")
        if self.scenario == "sensor_failure" and not self.sensor_id:
            raise ValueError("sensor_id is required for a sensor failure simulation")
        if self.scenario not in {"fire", "sensor_failure"} and (self.location_id or self.sensor_id):
            raise ValueError("location_id and sensor_id are only used by fire and sensor_failure scenarios")
        return self
