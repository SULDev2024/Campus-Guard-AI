import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from navigation.routes import router as navigation_router
from sensors.routes import create_sensor_router
from sensors.simulator import SensorEngine
from sensors.websocket import websocket_router
from detection.routes import create_detection_router
from detection.service import DetectionService
from detection.websocket import websocket_router as detection_websocket_router
from emergency.service import EmergencyService
from navigation.routes import navigation_graph

BUILDING_PATH = Path(__file__).resolve().parent.parent / "frontend" / "src" / "data" / "building.json"
with BUILDING_PATH.open(encoding="utf-8") as building_file:
    building_data = json.load(building_file)
seed_value = os.getenv("CAMPUSGUARD_SENSOR_SEED")
sensor_engine = SensorEngine(building_data, seed=int(seed_value) if seed_value else None)
detection_service = DetectionService(building_data, sensor_engine.sensors)
sensor_engine.detection_service = detection_service


@asynccontextmanager
async def lifespan(_: FastAPI):
    await sensor_engine.start()
    try:
        yield
    finally:
        await sensor_engine.stop()

app = FastAPI(title="CampusGuard AI API", version="0.6.0", lifespan=lifespan)
app.include_router(navigation_router)
app.include_router(create_sensor_router(sensor_engine))
app.include_router(websocket_router(sensor_engine))
app.include_router(create_detection_router(detection_service))
app.include_router(detection_websocket_router(detection_service))
emergency_service = EmergencyService(building_data, navigation_graph, detection_service,
    os.getenv("CAMPUSGUARD_SENSOR_DB", str(Path(__file__).resolve().parent / "data" / "sensor_history.sqlite3")))
detection_service.emergency_service = emergency_service
app.include_router(emergency_service.make_router())
app.include_router(emergency_service.websocket_router())
from dashboard import Dashboard
dashboard = Dashboard(sensor_engine, detection_service, emergency_service)
app.include_router(dashboard.router())
from assistant.tools import ToolRegistry
from assistant.service import AssistantService
from assistant.routes import create_assistant_router
assistant_service=AssistantService(ToolRegistry(building_data,navigation_graph,sensor_engine,detection_service,emergency_service,dashboard))
app.include_router(create_assistant_router(assistant_service))


@app.get("/api/health")
async def health_check() -> dict[str, str]:
    """Report whether the CampusGuard API is responding."""
    return {"status": "ok", "service": "CampusGuard AI API"}
from evaluation.routes import router as evaluation_router
app.include_router(evaluation_router())
