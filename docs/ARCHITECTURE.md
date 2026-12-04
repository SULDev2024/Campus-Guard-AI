# Architecture

One local FastAPI process hosts the application services. Vite serves the Three.js client and proxies `/api` and `/ws`. The canonical fictional geometry is `frontend/src/data/building.json`; the backend builds its graph from this file. There are no microservices or external map services.

SQLite is created on startup. Sensor and detection storage use the shared configured path; the demo launcher passes the same path to emergency storage. Sensor readings, incidents, risk samples, sessions, route versions, local assistance and administrator overrides are persisted. The deterministic assistant keeps bounded conversations in memory.

The evaluation API reads saved artifacts; it does not run experiments in HTTP handlers. Evaluation scripts directly exercise application services in isolated fixtures.

## Overall system

```mermaid
flowchart LR
 Student[Student Navigation] --> UI[Vite and vanilla JavaScript]
 Admin[Administrator Control Center] --> UI
 UI <--> Three[Three.js digital twin]
 UI <-->|REST and three WebSocket streams| API[FastAPI monolith]
 API --> Nav[NetworkX navigation engine]
 API --> Assistant[Offline deterministic assistant]
 Assistant --> Nav
 Assistant --> Emergency[Emergency routing and sessions]
 Sensors[Virtual IoT simulator] --> Detection[Rules and Isolation Forest]
 Detection --> Emergency
 API --> Sensors
 API --> Detection
 API --> Emergency
 Sensors --> DB[(SQLite)]
 Detection --> DB
 Emergency --> DB
 API --> Saved[Read-only scientific results]
 Eval[Offline evaluation modules] --> Saved
 Eval --> Nav
 Eval --> Detection
 Eval --> Emergency
```

[Diagram source](diagrams/system.mmd) ? [SVG export](diagrams/system.svg)

## Indoor navigation

```mermaid
flowchart TD
 Input[Selected start and destination] --> Pref[shortest / stairs / elevator / step_free]
 Geometry[Canonical building.json] --> Graph[95 nodes and 98 edges]
 Pref --> Filter[Filter blocked and ineligible edges]
 Graph --> Filter
 Filter --> Dijkstra[Weighted NetworkX Dijkstra]
 Dijkstra --> Available{Path available?}
 Available -->|Yes| Route[Segments and floor transitions]
 Route --> View[3D route and automatic floor separation]
 Route --> Steps[Step-by-step instructions]
 Available -->|No| Error[Explicit unavailable response]
```

[Diagram source](diagrams/navigation.mmd) ? [SVG export](diagrams/navigation.svg)

## Detection pipeline

```mermaid
flowchart TD
 Sensors[90 virtual sensors] --> Samples[Shared simulation cycle]
 Samples --> Quality[Validate freshness, status and values]
 Quality --> Features[Bounded rolling features and rates]
 Features --> Rules[Persistence rules and sensor corroboration]
 Features --> Forest[Environmental and vibration Isolation Forest]
 Forest --> Model[Persistent anomaly events]
 Rules --> Risk[Risk assessment and aggregation]
 Forest --> Risk
 Model --> Risk
 Risk --> Incidents[Deduplicated incident lifecycle]
 Incidents --> Store[SQLite persistence]
 Incidents --> Broadcast[WebSocket snapshots and changes]
 Broadcast --> Users[Student hazards and administrator monitoring]
 Incidents --> Emergency[Emergency refresh on changed hazard signature]
```

[Diagram source](diagrams/detection.mmd) ? [SVG export](diagrams/detection.svg)

## Dynamic emergency evacuation

```mermaid
flowchart TD
 Hazard[Incident or administrator simulation override] --> Areas[Map affected areas to graph edges]
 Areas --> Policy[Exclude unavailable, high-risk and ineligible edges]
 Policy --> Pause{Shaking or assessment pauses guidance?}
 Pause -->|Yes| Clear[Remove guidance and show policy state]
 Pause -->|No| Route[Weighted Dijkstra to eligible exits]
 Route --> Eligible{Eligible route remains?}
 Eligible -->|Yes| Visual[Versioned route and 3D visualization]
 Eligible -->|No| NoRoute[Explicit no-route or assistance-required state]
 NoRoute --> Assistance[Local simulated assistance request]
 Visual --> Monitor[Continuous hazard and session monitoring]
 NoRoute --> Monitor
 Clear --> Monitor
 Monitor --> Changed{Relevant conditions changed?}
 Changed -->|Yes| Invalidate[Invalidate old route before replacement]
 Invalidate --> Areas
 Changed -->|No| Monitor
```

[Diagram source](diagrams/evacuation.mmd) ? [SVG export](diagrams/evacuation.svg)

## Campus assistant

```mermaid
flowchart TD
 User[Natural-language request] --> Intent[Deterministic intent and entity recognition]
 Intent --> Context[Conversation context and missing-slot clarification]
 Context --> Tool[Typed supported application tool]
 Tool --> Query[Read room, route, sensors, risks or incidents]
 Tool --> Persist{Persistent action requested?}
 Persist -->|Yes| Prepare[Prepare explicit expiring confirmation]
 Prepare --> Confirm{Valid confirmation in student mode?}
 Confirm -->|Yes| Commit[Commit local session or assistance action]
 Confirm -->|No| Stop[No persistent change]
 Query --> Reply[Response and supported frontend visualization]
 Commit --> Reply
 Persist -->|No| Reply
```

[Diagram source](diagrams/assistant.mmd) ? [SVG export](diagrams/assistant.svg)

## Database tables

```mermaid
erDiagram
    readings {
        integer id PK
        text sensor_id
        text sensor_type
        real value
        text unit
        text timestamp
        text status
        text scenario
    }
    incidents {
        text incident_id PK
        text correlation_key
        text incident_type
        text severity
        text building_id
        text floor_ids
        text affected_location_ids
        text supporting_sensor_ids
        text detected_at
        text last_updated_at
        text status
        text acknowledged_at
        text resolved_at
        text explanation
        text data_source
        text risk_assessment_history
    }
    incident_events {
        integer id PK
        text incident_id
        text action
        text severity
        text status
        text timestamp
        text detail
    }
    risk_assessment_history {
        integer id PK
        text location_id
        text floor_id
        text risk_level
        integer risk_score
        text incident_type
        text sensor_ids
        text reasons
        text data_quality
        text timestamp
        text source
    }
    detection_metadata {
        text key PK
        text value
        text updated_at
    }
    emergency_sessions {
        text id PK
        text payload
        text updated_at
    }
    emergency_routes {
        integer id PK
        text session_id
        integer version
        text payload
        text created_at
    }
    emergency_assistance {
        text id PK
        text payload
        text updated_at
    }
    emergency_overrides {
        text id PK
        text payload
        text updated_at
    }
    emergency_override_history {
        integer id PK
        text payload
        text created_at
    }
    control_events {
        integer id PK
        text category
        text reference
        text action
        text timestamp
        text payload
    }
```

[Diagram source](diagrams/database.mmd) ? [SVG export](diagrams/database.svg)

## Project structure

```mermaid
flowchart TD
 Root[CampusGuard AI] --> Backend[backend]
 Root --> Frontend[frontend]
 Root --> Docs[docs]
 Root --> Scripts[scripts]
 Root --> Results[evaluation_results]
 Root --> CI[.github workflows and templates]
 Backend --> Services[navigation / sensors / detection / emergency / assistant]
 Backend --> Tests[tests]
 Backend --> Evaluation[evaluation]
 Frontend --> Modules[src/modules]
 Frontend --> Geometry[src/data/building.json]
 Docs --> Diagrams[diagrams and assets]
 Docs --> Guides[installation, API, demo and research guides]
```

[Diagram source](diagrams/structure.mmd) ? [SVG export](diagrams/structure.svg)

Database diagram fields are extracted from the actual schema definitions. SQLite declares **no foreign-key constraints** here. `incident_events.incident_id` refers to `incidents.incident_id` and `emergency_routes.session_id` refers to `emergency_sessions.id` by application convention only; payload JSON also carries identifiers. The ER diagram intentionally draws no enforced relationships. See the three `backend/*/storage.py` files for indexes, migrations and retention.
