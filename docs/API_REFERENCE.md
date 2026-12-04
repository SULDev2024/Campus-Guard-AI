# API reference

Generated from the running restored application OpenAPI document. Full request/response schemas are in [openapi.json](openapi.json). Swagger UI: `http://127.0.0.1:8021/docs`; ReDoc: `/redoc`. API version metadata remains `0.6.0`; restored Stage 9.1 is the project stage, not a fabricated API version.

No production authentication/authorization is implemented. Keep the API on loopback. Validation errors normally return 422; route errors include 404 unknown locations and 409 unavailable paths. Endpoint-specific errors are declared in the schema or raised by the service. State-changing routes affect only this simulation.

## Endpoints

### POST `/api/navigation/route`

Create Route

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/navigation__routes__RouteRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/sensors`

List Sensors

| Parameter | In | Required | Schema |
|---|---|---|---|
| floor_id | query | False | `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Floor Id"}` |
| sensor_type | query | False | `{"anyOf": [{"enum": ["temperature", "smoke", "vibration", "air_quality", "occupancy"], "type": "string"}, {"type": "null"}], "title": "Sensor Type"}` |
| status | query | False | `{"anyOf": [{"enum": ["online", "offline", "stale"], "type": "string"}, {"type": "null"}], "title": "Status"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/sensors/room/{room_id}`

Room Sensors

| Parameter | In | Required | Schema |
|---|---|---|---|
| room_id | path | True | `{"type": "string", "title": "Room Id"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/sensors/floor/{floor_id}`

Floor Sensors

| Parameter | In | Required | Schema |
|---|---|---|---|
| floor_id | path | True | `{"type": "string", "title": "Floor Id"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/sensors/{sensor_id}/history`

Sensor History

| Parameter | In | Required | Schema |
|---|---|---|---|
| sensor_id | path | True | `{"type": "string", "title": "Sensor Id"}` |
| limit | query | False | `{"type": "integer", "maximum": 1000, "minimum": 1, "default": 120, "title": "Limit"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/sensors/{sensor_id}`

Get Sensor

| Parameter | In | Required | Schema |
|---|---|---|---|
| sensor_id | path | True | `{"type": "string", "title": "Sensor Id"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/simulation/status`

Simulation Status

Responses: 200 Successful Response

### POST `/api/simulation/scenario`

Set Scenario

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/ScenarioRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/simulation/reset`

Reset Simulation

Responses: 200 Successful Response

### GET `/api/detection/status`

Detection Status

Responses: 200 Successful Response

### GET `/api/risk/building`

Building Risk

Responses: 200 Successful Response

### GET `/api/risk/floors`

Floor Risks

Responses: 200 Successful Response

### GET `/api/risk/locations`

Location Risks

| Parameter | In | Required | Schema |
|---|---|---|---|
| floor_id | query | False | `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Floor Id"}` |
| risk_level | query | False | `{"anyOf": [{"enum": ["unknown", "normal", "warning", "high", "critical"], "type": "string"}, {"type": "null"}], "title": "Risk Level"}` |
| limit | query | False | `{"type": "integer", "maximum": 500, "minimum": 1, "default": 100, "title": "Limit"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/incidents/active`

Active Incidents

| Parameter | In | Required | Schema |
|---|---|---|---|
| limit | query | False | `{"type": "integer", "maximum": 500, "minimum": 1, "default": 100, "title": "Limit"}` |
| offset | query | False | `{"type": "integer", "minimum": 0, "default": 0, "title": "Offset"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/incidents`

List Incidents

| Parameter | In | Required | Schema |
|---|---|---|---|
| status | query | False | `{"anyOf": [{"enum": ["active", "acknowledged", "recovering", "resolved"], "type": "string"}, {"type": "null"}], "title": "Status"}` |
| incident_type | query | False | `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Incident Type"}` |
| severity | query | False | `{"anyOf": [{"enum": ["warning", "high", "critical"], "type": "string"}, {"type": "null"}], "title": "Severity"}` |
| limit | query | False | `{"type": "integer", "maximum": 200, "minimum": 1, "default": 50, "title": "Limit"}` |
| offset | query | False | `{"type": "integer", "minimum": 0, "default": 0, "title": "Offset"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/incidents/{incident_id}/history`

Incident History

| Parameter | In | Required | Schema |
|---|---|---|---|
| incident_id | path | True | `{"type": "string", "title": "Incident Id"}` |
| limit | query | False | `{"type": "integer", "maximum": 500, "minimum": 1, "default": 100, "title": "Limit"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/incidents/{incident_id}`

Get Incident

| Parameter | In | Required | Schema |
|---|---|---|---|
| incident_id | path | True | `{"type": "string", "title": "Incident Id"}` |

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/incidents/{incident_id}/acknowledge`

Acknowledge Incident

| Parameter | In | Required | Schema |
|---|---|---|---|
| incident_id | path | True | `{"type": "string", "title": "Incident Id"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/emergency/status`

Get Status

Responses: 200 Successful Response

### GET `/api/emergency/exits`

Exits

Responses: 200 Successful Response

### GET `/api/emergency/restrictions`

Restrictions

Responses: 200 Successful Response

### POST `/api/emergency/route`

Route

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/emergency__service__RouteRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/emergency/sessions`

Create Session

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/SessionRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/emergency/sessions/{session_id}`

Get Session

| Parameter | In | Required | Schema |
|---|---|---|---|
| session_id | path | True | `{"type": "string", "title": "Session Id"}` |

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/emergency/sessions/{session_id}/location`

Update Location

| Parameter | In | Required | Schema |
|---|---|---|---|
| session_id | path | True | `{"type": "string", "title": "Session Id"}` |

Request body: `{"required": true, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/LocationRequest"}}}}`

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/emergency/sessions/{session_id}/end`

End Session

| Parameter | In | Required | Schema |
|---|---|---|---|
| session_id | path | True | `{"type": "string", "title": "Session Id"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/emergency/assistance`

List Assistance

Responses: 200 Successful Response

### POST `/api/emergency/assistance`

Assistance

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/AssistanceRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/emergency/assistance/{request_id}/{action}`

Update Assistance

| Parameter | In | Required | Schema |
|---|---|---|---|
| request_id | path | True | `{"type": "string", "title": "Request Id"}` |
| action | path | True | `{"type": "string", "title": "Action"}` |

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/emergency/overrides`

Set Override

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/OverrideRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/emergency/overrides/post-shaking-clearance`

Clear Shaking

Responses: 200 Successful Response

### POST `/api/emergency/overrides/reset`

Reset Overrides

Responses: 200 Successful Response

### GET `/api/dashboard/overview`

Overview

Responses: 200 Successful Response

### GET `/api/dashboard/sessions`

Sessions

| Parameter | In | Required | Schema |
|---|---|---|---|
| limit | query | False | `{"type": "integer", "maximum": 100, "minimum": 1, "default": 50, "title": "Limit"}` |
| offset | query | False | `{"type": "integer", "minimum": 0, "default": 0, "title": "Offset"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/dashboard/events`

Events

| Parameter | In | Required | Schema |
|---|---|---|---|
| limit | query | False | `{"type": "integer", "maximum": 100, "minimum": 1, "default": 50, "title": "Limit"}` |
| offset | query | False | `{"type": "integer", "minimum": 0, "default": 0, "title": "Offset"}` |
| category | query | False | `{"anyOf": [{"enum": ["incident", "route", "assistance", "override"], "type": "string"}, {"type": "null"}], "title": "Category"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/dashboard/analytics`

Analytics

Responses: 200 Successful Response

### GET `/api/dashboard/incidents`

Incidents

| Parameter | In | Required | Schema |
|---|---|---|---|
| limit | query | False | `{"type": "integer", "maximum": 100, "minimum": 1, "default": 25, "title": "Limit"}` |
| offset | query | False | `{"type": "integer", "minimum": 0, "default": 0, "title": "Offset"}` |
| floor_id | query | False | `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Floor Id"}` |
| location_id | query | False | `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Location Id"}` |
| status | query | False | `{"anyOf": [{"enum": ["active", "acknowledged", "recovering", "resolved"], "type": "string"}, {"type": "null"}], "title": "Status"}` |
| severity | query | False | `{"anyOf": [{"enum": ["warning", "high", "critical"], "type": "string"}, {"type": "null"}], "title": "Severity"}` |
| incident_type | query | False | `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Incident Type"}` |
| since | query | False | `{"anyOf": [{"type": "string", "format": "date-time"}, {"type": "null"}], "title": "Since"}` |
| until | query | False | `{"anyOf": [{"type": "string", "format": "date-time"}, {"type": "null"}], "title": "Until"}` |

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/assistant/status`

Status

Responses: 200 Successful Response

### POST `/api/assistant/message`

Message

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/MessageRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### POST `/api/assistant/clear`

Clear

Request body: `{"content": {"application/json": {"schema": {"$ref": "#/components/schemas/ClearRequest"}}}, "required": true}`

Responses: 200 Successful Response, 422 Validation Error

### GET `/api/health`

Health Check

Report whether the CampusGuard API is responding.

Responses: 200 Successful Response

### GET `/api/evaluation/results`

Results

Responses: 200 Successful Response

### GET `/api/evaluation/charts/{name}`

Chart

| Parameter | In | Required | Schema |
|---|---|---|---|
| name | path | True | `{"type": "string", "title": "Name"}` |

Responses: 200 Successful Response, 422 Validation Error

## Verified request and response examples

```json
{
  "source": "room-101",
  "destination": "room-306",
  "preference": "stairs"
}
```

Send this body to `POST /api/navigation/route` with `Content-Type: application/json`. [Actual local response](api-route-example.json) includes graph nodes, route segments, floor transitions, distances and instructions.

`GET /api/health` returns:

```json
{
  "status": "ok",
  "service": "CampusGuard AI API"
}
```

An unknown destination returns 404; malformed or invalid preference input returns 422; a disconnected route returns 409. Emergency no-route and assistance states are domain responses and must not be replaced with normal guidance. Consult OpenAPI schemas for complete fields.

## WebSocket streams

| Path | Purpose |
|---|---|
| `/ws/sensors` | Initial telemetry snapshot and bounded batched updates |
| `/ws/incidents` | Initial incident/risk snapshot and subsequent changes |
| `/ws/emergency` | Session snapshots, route invalidation and versioned updates |

Streams are local and unauthenticated; clients must handle reconnect snapshots, unavailable data and stale route versions. Limits include bounded queues, bounded assistant sessions and simulated?not physical?telemetry.
