from __future__ import annotations

import asyncio
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from .models import ScenarioRequest, SensorType


def create_sensor_router(engine) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["sensors"])

    @router.get("/sensors")
    async def list_sensors(floor_id: str | None = None, sensor_type: SensorType | None = None,
                           status: Literal["online", "offline", "stale"] | None = None) -> dict:
        values = engine.snapshot()
        if floor_id:
            if floor_id not in {floor["id"] for floor in engine.building["floors"]}: raise HTTPException(404, "Unknown floor")
            values = [item for item in values if item["floorId"] == floor_id]
        if sensor_type:
            values = [item for item in values if item["type"] == sensor_type]
        if status:
            values = [item for item in values if item["status"] == status]
        return {"count": len(values), "sensors": values}

    @router.get("/sensors/room/{room_id}")
    async def room_sensors(room_id: str) -> dict:
        valid = {room["id"] for floor in engine.building["floors"] for room in floor["rooms"]}
        if room_id not in valid: raise HTTPException(404, "Unknown room")
        values = [item for item in engine.snapshot() if item["roomId"] == room_id]
        return {"count": len(values), "sensors": values}

    @router.get("/sensors/floor/{floor_id}")
    async def floor_sensors(floor_id: str) -> dict:
        if floor_id not in {floor["id"] for floor in engine.building["floors"]}: raise HTTPException(404, "Unknown floor")
        values = [item for item in engine.snapshot() if item["floorId"] == floor_id]
        return {"count": len(values), "sensors": values}

    @router.get("/sensors/{sensor_id}/history")
    async def sensor_history(sensor_id: str, limit: int = Query(default=120, ge=1, le=1000)) -> dict:
        if sensor_id not in engine.sensors: raise HTTPException(404, "Unknown sensor")
        values = await asyncio.to_thread(engine.storage.history, sensor_id, limit)
        return {"sensorId": sensor_id, "count": len(values), "readings": values}

    @router.get("/sensors/{sensor_id}")
    async def get_sensor(sensor_id: str) -> dict:
        sensor = engine.sensors.get(sensor_id)
        if not sensor: raise HTTPException(404, "Unknown sensor")
        return sensor.public(engine.status(sensor))

    @router.get("/simulation/status")
    async def simulation_status() -> dict:
        return engine.simulation_status()

    @router.post("/simulation/scenario")
    async def set_scenario(request: ScenarioRequest) -> dict:
        if request.scenario == "fire":
            room_ids = {room["id"] for floor in engine.building["floors"] for room in floor["rooms"]}
            corridor_ids = {floor["corridor"]["id"] for floor in engine.building["floors"]}
            if request.location_id not in room_ids | corridor_ids: raise HTTPException(404, "Unknown room or corridor location")
            location_id = request.location_id
            candidates = [s for s in engine.sensors.values() if s.sensor_type == "smoke" and (s.room_id == location_id or s.associated_element_id == location_id)]
            if not candidates: raise HTTPException(404, "No smoke sensor at that location")
            target_sensor = candidates[0]
            result = engine.set_scenario(request.scenario, location_id, target_sensor_id=target_sensor.sensor_id)
            return result
        if request.scenario == "sensor_failure" and request.sensor_id not in engine.sensors:
            raise HTTPException(404, "Unknown sensor")
        result = engine.set_scenario(request.scenario, request.location_id, request.sensor_id)
        return result

    @router.post("/simulation/reset")
    async def reset_simulation() -> dict:
        return engine.set_scenario("normal")

    return router
