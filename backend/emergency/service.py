from __future__ import annotations

import asyncio
from time import perf_counter
import networkx as nx
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from .config import POLICY
from .hazard_mapper import map_hazards
from .router import calculate_emergency_route, now
from .storage import EmergencyStorage
from .graph_policy import filtered_graph


class RouteRequest(BaseModel):
    source: str = Field(min_length=1)
    accessibility_profile: Literal["standard", "limited_mobility", "step_free", "assistance_required"] = "standard"


class SessionRequest(RouteRequest):

    pass


class LocationRequest(BaseModel):
    location_id: str = Field(min_length=1)


class AssistanceRequest(BaseModel):
    location_id: str = Field(min_length=1)
    requirement: str = Field(min_length=1, max_length=80)
    message: str = Field(default="", max_length=240)


class OverrideRequest(BaseModel):
    element_id: str = Field(min_length=1)
    unavailable: bool = True
    override_type: str = "availability"
    congestion: float = Field(default=0.0, ge=0.0, le=1.0)


class EmergencyService:
    def __init__(self, building, graph, detection, db_path):
        self.building, self.graph, self.detection = building, graph, detection
        self.storage = EmergencyStorage(db_path)
        self.storage.initialize()
        self.sessions = {item["sessionId"]: item for item in self.storage.load_active_sessions()}
        self.clients: dict[WebSocket, asyncio.Queue] = {}
        self.subscriptions = {}
        self.lock = asyncio.Lock()
        self.shaking_seen = False

    def state(self):
        incidents = [i.to_dict() for i in self.detection.incidents.list(active_only=True)]
        shaking = [i for i in incidents if i["incidentType"] == "abnormal_shaking"]
        if shaking:
            self.shaking_seen = True
        overrides = self.storage.list_overrides()
        last_shaking = max((i.last_updated_at for i in self.detection.incidents.list()
                            if i.incident_type == "abnormal_shaking"), default="")
        self.shaking_seen = self.shaking_seen or bool(last_shaking)
        cleared = any(x.get("overrideType") == "post_shaking_clearance" and x.get("cleared")
                      and x.get("updatedAt", "") > last_shaking for x in overrides)
        return {"activeIncidents": incidents, "shakingActive": bool(shaking),
                "conflictingHazards": bool(shaking and any(i['incidentType'] == 'potential_fire' for i in incidents)),
                "postShakingAssessmentRequired": self.shaking_seen and not shaking and not cleared,
                "postShakingCleared": cleared, "simulationOnly": True}

    def associations(self):
        overrides = self.storage.list_overrides()
        unavailable = {x["elementId"] for x in overrides if x.get("unavailable") and x.get("overrideType") == "availability"}
        incidents = [i.to_dict() for i in self.detection.incidents.list(active_only=True)]
        risks = {k: v.to_dict() for k, v in self.detection.current["locations"].items()}
        return map_hazards(self.graph, self.building, incidents, risks, unavailable)

    def route(self, source, profile="standard"):
        started = perf_counter()
        state = self.state()
        if state["conflictingHazards"]:
            return {"status": "authorized_guidance_required", "available": False, "sourceId": source,
                    "message": "Simultaneous simulated fire and shaking require authorized emergency guidance.",
                    "restrictions": self.associations()}
        if state["shakingActive"]:
            result = calculate_emergency_route(self.graph, source, self.building, self.associations(), profile, shaking_active=True)
            result["restrictions"] = self.associations()
            return result
        if state["postShakingAssessmentRequired"]:
            return {"status": "post_shaking_assessment_required", "available": False, "sourceId": source,
                    "message": "Post-shaking route assessment is required. Structural integrity is not assessed by this model.",
                    "restrictions": self.associations()}
        congestion = {}
        occupancy_limitations = []
        if POLICY.occupancy_congestion_enabled:
            # Room occupancy is demand, never measured corridor density. Allocate
            # demand to the nearest stair approach on that floor in a static model.
            demand = {}
            features = getattr(self.detection, 'latest_features', {})
            for floor in self.building['floors']:
                floor_graph = self.graph.subgraph([n for n,d in self.graph.nodes(data=True) if d['floor_id'] == floor['id']])
                entrances = [n for n,d in floor_graph.nodes(data=True) if d['node_type'] == 'staircase-entrance']
                for room in floor['rooms']:
                    feature = features.get(room['id'], {})
                    if feature.get('dataQuality') != 'good' or feature.get('occupancy') is None:
                        occupancy_limitations.append(f"Occupancy demand unavailable at {room['id']}; no zero-person assumption.")
                        continue
                    paths = [nx.shortest_path(floor_graph, room['id'], target, weight='distance_m') for target in entrances]
                    if not paths: continue
                    path = min(paths, key=lambda p: nx.path_weight(floor_graph, p, 'distance_m'))
                    for left,right in zip(path,path[1:]):
                        edge = frozenset((left,right))
                        demand[edge] = demand.get(edge,0) + feature['occupancy']
            congestion.update({edge:min(1, people/POLICY.demonstration_capacity_people) for edge,people in demand.items()})
        for override in self.storage.list_overrides():
            if override.get("overrideType") != "congestion": continue
            for left, right in self.graph.edges:
                ids = {self.graph.nodes[left].get("associated_element_id"), self.graph.nodes[right].get("associated_element_id")}
                if override["elementId"] in ids:
                    congestion[frozenset((left, right))] = max(congestion.get(frozenset((left, right)), 0), override["congestion"])
        result = calculate_emergency_route(self.graph, source, self.building, self.associations(), profile, congestion,
                                           shaking_cleared=state["postShakingCleared"])
        result["restrictions"] = self.associations()
        for route in [result.get('preferredRoute'), *result.get('alternativeRoutes', [])]:
            if route:
                route['calculationTimeMs'] = round((perf_counter()-started)*1000,3)
                route['dataQualityLimitations'] += occupancy_limitations
                route['congestionModel'] = 'Room occupancy allocated to nearest same-floor staircase; static demonstration demand, not measured crowd density. Capacity 60 people; maximum 24 equivalent meters per edge.'
        return result

    async def broadcast(self, message):
        stale = []
        for ws, queue in list(self.clients.items()):
            target = message.get('sessionId') or message.get('session', {}).get('sessionId')
            if target and self.subscriptions.get(ws) != target:
                continue
            try:
                queue.put_nowait(message)
            except Exception:
                try:
                    queue.get_nowait()
                    queue.task_done()
                    queue.put_nowait(message)
                except Exception:
                    stale.append(ws)
        for ws in stale:
            self.clients.pop(ws, None)

    async def refresh_sessions(self, reason="risk_or_incident_update"):
        async with self.lock:
            for session in self.sessions.values():
                if session["status"] != "active":
                    continue
                old = session.get("route") or {}
                new = self.route(session["currentLocationId"], session["accessibilityProfile"])
                route = new.get("preferredRoute")
                old_edges = {frozenset((s["fromNodeId"], s["toNodeId"])) for s in old.get("segments", [])}
                permitted_edges = {frozenset((item["fromNodeId"], item["toNodeId"])) for item in self.associations()
                                   if item.get("available") and item.get("riskLevel") not in {"high", "critical"}}
                invalid = bool(old_edges and not old_edges.issubset(permitted_edges))
                proposed_change = ([(s['fromNodeId'], s['toNodeId']) for s in old.get('segments', [])] != [(s['fromNodeId'], s['toNodeId']) for s in (route or {}).get('segments', [])]
                                   or old.get("destinationId") != (route or {}).get("destinationId"))
                near_tie = (not invalid and old.get("modeledCostM") is not None and route
                            and route.get("modeledCostM", 0) >= old["modeledCostM"] - 15.0)
                invalid = invalid or bool(old and new.get('status') != 'available')
                changed = invalid or new.get("status") != session.get('routeStatus') or (proposed_change and not near_tie)
                if not changed:
                    continue
                previous = session["routeVersion"]
                if invalid:
                    await self.broadcast({"type": "route_invalidated", "sessionId": session['sessionId'],
                        "routeVersion": previous + 1, "reason": reason, "timestamp": now()})
                session["routeVersion"] += 1
                session["route"] = route
                session["routeStatus"] = new["status"]
                session['message'] = new.get('message')
                session['restrictions'] = self.associations()
                session['activeIncidentReferences'] = [i['incidentId'] for i in self.state()['activeIncidents']]
                session["invalidatedReason"] = reason if invalid else None
                session["updatedAt"] = now()
                self.storage.save_session(session)
                await self.broadcast({"type": "route_update", "sessionId": session["sessionId"],
                    "previousVersion": previous, "routeVersion": session["routeVersion"],
                    "invalidated": invalid, "reason": reason, "status": new["status"],
                    "route": route, "restrictions": self.associations(), "timestamp": session["updatedAt"]})

    def make_router(self):
        router = APIRouter(prefix="/api/emergency", tags=["emergency simulation"])

        @router.get("/status")
        async def get_status():
            return {**self.state(), "policy": {"warningPenaltyM": POLICY.warning_penalty_m,
                "unknownPenaltyM": POLICY.unknown_penalty_m, "elevatorsAllowed": False}}

        @router.get("/exits")
        async def exits():
            associations = self.associations()
            output = []
            for item in self.building["emergencyExits"]:
                incident = next((x for x in associations if item['id'] in {x['fromNodeId'],x['toNodeId']} and not x["available"]), None)
                output.append({"exitId": item["id"], "name": item["name"], "available": incident is None,
                               "reason": incident["blockingReason"] if incident else None})
            return {"exits": output, "simulationOnly": True}

        @router.get("/restrictions")
        async def restrictions():
            return {"connections": self.associations(), "timestamp": now()}

        @router.post("/route")
        async def route(request: RouteRequest):
            if request.source not in self.graph:
                from fastapi import HTTPException
                raise HTTPException(404, "Unknown navigation location")
            try:
                return self.route(request.source, request.accessibility_profile)
            except ValueError as error:
                from fastapi import HTTPException
                raise HTTPException(422, str(error)) from error

        @router.post("/sessions")
        async def create_session(request: SessionRequest):
            if request.source not in self.graph:
                from fastapi import HTTPException
                raise HTTPException(404, "Unknown navigation location")
            try:
                result = self.route(request.source, request.accessibility_profile)
            except ValueError as error:
                from fastapi import HTTPException
                raise HTTPException(422, str(error)) from error
            session = {"sessionId": f"evac-{uuid4().hex[:12]}", "currentLocationId": request.source,
                "accessibilityProfile": request.accessibility_profile, "route": result.get("preferredRoute"),
                "routeStatus": result["status"], "routeVersion": 1, "updatedAt": now(), "status": "active",
                "activeIncidentReferences": [i["incidentId"] for i in self.state()["activeIncidents"]],
                "restrictions": result.get("restrictions", [])}
            session['message'] = result.get('message')
            self.sessions[session["sessionId"]] = session
            self.storage.save_session(session)
            await self.broadcast({"type": "session_update", "session": session})
            return session

        @router.get("/sessions/{session_id}")
        async def get_session(session_id: str):
            from fastapi import HTTPException
            session = self.sessions.get(session_id)
            if session is None: raise HTTPException(404, "Unknown evacuation session")
            return session

        @router.post("/sessions/{session_id}/location")
        async def update_location(session_id: str, request: LocationRequest):
            from fastapi import HTTPException
            session = self.sessions.get(session_id)
            if not session: raise HTTPException(404, "Unknown evacuation session")
            if session['status'] != 'active': raise HTTPException(409, 'Session has ended')
            if request.location_id not in self.graph: raise HTTPException(404, "Unknown navigation location")
            result = self.route(request.location_id, session["accessibilityProfile"])
            session.update(currentLocationId=request.location_id, route=result.get("preferredRoute"), routeStatus=result["status"], routeVersion=session["routeVersion"] + 1, updatedAt=now(), restrictions=result.get("restrictions", []))
            self.storage.save_session(session)
            await self.broadcast({"type": "route_update", "sessionId": session_id, "routeVersion": session["routeVersion"], "invalidated": True, "reason": "selected_location_changed", "status": result["status"], "route": session["route"], "restrictions": session["restrictions"], "timestamp": session["updatedAt"]})
            return session

        @router.post("/sessions/{session_id}/end")
        async def end_session(session_id: str):
            from fastapi import HTTPException
            session = self.sessions.get(session_id)
            if not session: raise HTTPException(404, "Unknown evacuation session")
            session.update(status="ended", updatedAt=now(), route=None)
            self.storage.save_session(session)
            return session

        @router.post("/assistance")
        async def assistance(request: AssistanceRequest):
            from fastapi import HTTPException
            if request.location_id not in self.graph: raise HTTPException(404, "Unknown navigation location")
            item = {"requestId": f"assist-{uuid4().hex[:12]}", "locationId": request.location_id,
                    "requirement": request.requirement, "message": request.message.strip(), "status": "requested",
                    "createdAt": now(), "updatedAt": now(), "simulationOnly": True}
            self.storage.save_assistance(item)
            await self.broadcast({"type": "assistance_update", "request": item})
            return item

        @router.get("/assistance")
        async def list_assistance(): return {"requests": self.storage.list_assistance(), "simulationOnly": True}

        @router.post("/assistance/{request_id}/{action}")
        async def update_assistance(request_id: str, action: str):
            from fastapi import HTTPException
            if action not in {"acknowledge", "resolve"}: raise HTTPException(422, "Action must be acknowledge or resolve")
            item = next((x for x in self.storage.list_assistance() if x["requestId"] == request_id), None)
            if not item: raise HTTPException(404, "Unknown assistance request")
            item.update(status="acknowledged" if action == "acknowledge" else "resolved", updatedAt=now())
            self.storage.save_assistance(item)
            await self.broadcast({"type": "assistance_update", "request": item})
            return item

        @router.post("/overrides")
        async def set_override(request: OverrideRequest):
            from fastapi import HTTPException
            valid = {x["id"] for x in self.building["stairs"] + self.building["emergencyExits"]}
            valid |= {f["corridor"]["id"] for f in self.building["floors"]}
            if request.element_id not in valid: raise HTTPException(404, "Unknown override element")
            if request.override_type not in {"availability", "congestion"}: raise HTTPException(422, "override_type must be availability or congestion")
            item = {"overrideId": f"override-{uuid4().hex[:12]}", "elementId": request.element_id,
                    "unavailable": request.unavailable if request.override_type == "availability" else False,
                    "congestion": request.congestion, "overrideType": request.override_type, "administratorControlled": True,
                    "updatedAt": now()}
            self.storage.save_override(item)
            await self.refresh_sessions("administrator_simulation_override")
            await self.broadcast({'type': 'restrictions_update', 'restrictions': self.associations(), 'timestamp': now()})
            return item

        @router.post("/overrides/post-shaking-clearance")
        async def clear_shaking():
            from fastapi import HTTPException
            if self.state()["shakingActive"]: raise HTTPException(409, "Clearance cannot be recorded while simulated shaking remains active")
            item = {"overrideId": f"override-{uuid4().hex[:12]}", "elementId": "building",
                    "overrideType": "post_shaking_clearance", "cleared": True, "administratorControlled": True, "updatedAt": now()}
            self.storage.save_override(item)
            await self.refresh_sessions("administrator_simulation_post_shaking_clearance")
            return {"status": "assessment_recorded", **item}

        @router.post("/overrides/reset")
        async def reset_overrides():
            self.storage.clear_overrides()
            await self.broadcast({"type": "emergency_state", "state": self.state(), "timestamp": now()})
            await self.refresh_sessions("simulation_overrides_reset")
            return {"status": "reset", "simulationOnly": True}

        return router

    def websocket_router(self):
        router = APIRouter()

        @router.websocket("/ws/emergency")
        async def ws_emergency(websocket: WebSocket):
            await websocket.accept()
            if len(self.clients) >= 50:
                await websocket.close(code=1013, reason="Emergency update capacity reached")
                return
            queue: asyncio.Queue = asyncio.Queue(maxsize=16)
            self.clients[websocket] = queue
            session_id = websocket.query_params.get('session_id')
            self.subscriptions[websocket] = session_id
            async def sender():
                while True:
                    try:
                        payload = await asyncio.wait_for(queue.get(), timeout=5)
                    except asyncio.TimeoutError:
                        await websocket.send_json({'type': 'heartbeat', 'timestamp': now()})
                        continue
                    try: await websocket.send_json(payload)
                    finally: queue.task_done()
            sender_task = asyncio.create_task(sender())
            try:
                await websocket.send_json({"type": "snapshot", "state": self.state(),
                    "session": self.sessions.get(session_id), 'restrictions': self.associations(), "timestamp": now()})
                while True:
                    await websocket.receive_text()
            except WebSocketDisconnect:
                self.clients.pop(websocket, None)
            except Exception:
                self.clients.pop(websocket, None)
            finally:
                self.clients.pop(websocket, None)
                self.subscriptions.pop(websocket, None)
                sender_task.cancel()
                await asyncio.gather(sender_task, return_exceptions=True)
        return router
