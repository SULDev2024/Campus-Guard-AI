from __future__ import annotations

import asyncio
from typing import Literal

from fastapi import APIRouter, HTTPException, Query


def create_detection_router(service) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["detection", "risk", "incidents"])
    storage = service.storage

    @router.get("/detection/status")
    async def detection_status() -> dict:
        return service.status()

    @router.get("/risk/building")
    async def building_risk() -> dict:
        assessment = service.current["building"]
        return assessment.to_dict() if assessment else {"locationId": service.building["buildingId"], "riskLevel": "unknown", "riskScore": 0, "dataQuality": "unavailable", "reasons": ["Detection has not received sensor readings yet."]}

    @router.get("/risk/floors")
    async def floor_risks() -> dict:
        values = [item.to_dict() for item in service.current["floors"].values()]
        return {"count": len(values), "assessments": values, "timestamp": service.last_analyzed_at}

    @router.get("/risk/locations")
    async def location_risks(floor_id: str | None = None, risk_level: Literal["unknown", "normal", "warning", "high", "critical"] | None = None,
                             limit: int = Query(default=100, ge=1, le=500)) -> dict:
        valid_floors = {floor["id"] for floor in service.building["floors"]}
        if floor_id and floor_id not in valid_floors:
            raise HTTPException(404, "Unknown floor")
        values = [item.to_dict() for item in service.current["locations"].values()]
        if floor_id: values = [item for item in values if item["floorId"] == floor_id]
        if risk_level: values = [item for item in values if item["riskLevel"] == risk_level]
        return {"count": len(values), "assessments": values[:limit], "timestamp": service.last_analyzed_at}

    @router.get("/incidents/active")
    async def active_incidents(limit: int = Query(default=100, ge=1, le=500), offset: int = Query(default=0, ge=0)) -> dict:
        items, total = await asyncio.to_thread(storage.list_incidents, limit=limit, offset=offset, active=True)
        return {"count": len(items), "total": total, "incidents": items}

    @router.get("/incidents")
    async def list_incidents(status: Literal["active", "acknowledged", "recovering", "resolved"] | None = None,
                             incident_type: str | None = None,
                             severity: Literal["warning", "high", "critical"] | None = None,
                             limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0)) -> dict:
        items, total = await asyncio.to_thread(storage.list_incidents, status=status, incident_type=incident_type, severity=severity, limit=limit, offset=offset)
        return {"count": len(items), "total": total, "limit": limit, "offset": offset, "incidents": items}

    @router.get("/incidents/{incident_id}/history")
    async def incident_history(incident_id: str, limit: int = Query(default=100, ge=1, le=500)) -> dict:
        incident = await asyncio.to_thread(storage.incident, incident_id)
        if incident is None: raise HTTPException(404, "Unknown incident")
        values = await asyncio.to_thread(storage.history, incident_id, limit)
        return {"incidentId": incident_id, "count": len(values), "events": values}

    @router.get("/incidents/{incident_id}")
    async def get_incident(incident_id: str) -> dict:
        incident = await asyncio.to_thread(storage.incident, incident_id)
        if incident is None: raise HTTPException(404, "Unknown incident")
        return incident

    @router.post("/incidents/{incident_id}/acknowledge")
    async def acknowledge_incident(incident_id: str) -> dict:
        incident = await service.acknowledge(incident_id)
        if incident is None: raise HTTPException(404, "Unknown incident")
        if incident["status"] == "resolved": raise HTTPException(409, "Resolved incidents cannot be acknowledged")
        return incident

    return router
