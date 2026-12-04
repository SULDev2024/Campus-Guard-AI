from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .building_graph import build_navigation_graph, load_building_data
from .router import InvalidLocationError, RouteUnavailableError, calculate_route


router = APIRouter(prefix="/api/navigation", tags=["navigation"])
building_data = load_building_data()
navigation_graph = build_navigation_graph(building_data)


class RouteRequest(BaseModel):
    source: str = Field(min_length=1, description="Room or building-element ID")
    destination: str = Field(min_length=1, description="Room or building-element ID")
    preference: Literal["shortest", "stairs", "elevator", "step_free"] = "shortest"


@router.post("/route")
def create_route(request: RouteRequest) -> dict:
    try:
        return calculate_route(navigation_graph, request.source, request.destination, request.preference)
    except InvalidLocationError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except RouteUnavailableError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
