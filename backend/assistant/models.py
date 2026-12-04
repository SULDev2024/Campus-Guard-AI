from typing import Literal, Any
from pydantic import BaseModel, ConfigDict, Field

Intent = Literal['find_room','show_floor','normal_route','room_information','sensor_readings',
    'occupancy','risk','active_incidents','incident_location','exit_availability','emergency_route',
    'explain_route','assistance','start_session','end_session','capabilities','unknown','unsupported']
Profile = Literal['standard','limited_mobility','step_free','assistance_required']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class ApplicationContext(StrictModel):
    ui_mode: Literal['student','admin'] = 'student'
    current_location_id: str | None = Field(None,max_length=100)


class MessageRequest(StrictModel):
    message: str = Field(min_length=1,max_length=1000)
    session_id: str | None = Field(None,min_length=20,max_length=100)
    context: ApplicationContext = Field(default_factory=ApplicationContext)
    confirmation_token: str | None = Field(None,min_length=20,max_length=100)


class ClearRequest(StrictModel):
    session_id: str = Field(min_length=20,max_length=100)


class ToolArguments(StrictModel):
    location_id: str | None = Field(None,max_length=100)
    floor_id: str | None = Field(None,max_length=100)
    source: str | None = Field(None,max_length=100)
    destination: str | None = Field(None,max_length=100)
    preference: Literal['shortest','stairs','elevator','step_free'] = 'shortest'
    profile: Profile = 'standard'
    sensor_type: Literal['temperature','smoke','vibration','air_quality','occupancy'] | None = None
    incident_type: Literal['potential_fire','abnormal_shaking','sensor_failure','environmental_anomaly','occupancy_anomaly','air_quality_anomaly'] | None = None
    requirement: str | None = Field(None,min_length=1,max_length=80)


class FrontendAction(StrictModel):
    type: Literal['focus_room','select_floor','display_normal_route','display_emergency_route',
        'open_hazard_view','highlight_incident','open_sensor_details','open_assistance_form',
        'show_exit_status','clear_route','adopt_emergency_session']
    payload: dict[str,Any] = Field(default_factory=dict)


class Response(StrictModel):
    session_id: str
    response: str
    intent: Intent
    entities: dict[str,Any]
    tool_results: list[dict[str,Any]] = Field(default_factory=list)
    actions: list[FrontendAction] = Field(default_factory=list)
    clarification: dict[str,Any] | None = None
    confirmation: dict[str,Any] | None = None
    timestamp: str
    provider: dict[str,Any]
    simulation_only: bool = True
