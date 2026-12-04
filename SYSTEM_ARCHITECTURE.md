# CampusGuard AI system architecture

One local Vite/vanilla-JavaScript client shares a Three.js renderer between Student Navigation and nine administrator pages. The interface selector is a demonstration control, not authentication. Canonical geometry, IDs and coordinates are in `frontend/src/data/building.json`. FastAPI initializes a 90-sensor simulator, DetectionService, EmergencyService, Dashboard and AssistantService in one process. SQLite stores telemetry, risks, incidents, emergency sessions, versions, assistance and audit events. Default assistant interpretation is deterministic and offline. No cloud service or real emergency dispatch exists.

```mermaid
flowchart TB
  Student[Student Navigation] --> Client[Shared browser stores and Three.js twin]
  Admin[Administrator Control Center] --> Client
  Geometry[building.json] --> Client
  Geometry --> Graph[NetworkX canonical graph]
  Client <-->|REST /api| API[FastAPI]
  API --> Graph
  API --> Sim[90 virtual sensors]
  Sim --> Detect[Rules and Isolation Forest]
  Detect --> Risk[Risk and incident lifecycle]
  Risk --> Emergency[Emergency policy and versioned sessions]
  Graph --> Emergency
  API --> Assistant[Deterministic assistant and typed tools]
  Assistant --> Emergency
  Assistant --> Graph
  API <--> DB[(SQLite)]
  API --> Research[Read-only saved evaluation results and charts]
  Sim -->|/ws/sensors| Client
  Risk -->|/ws/incidents| Client
  Emergency -->|/ws/emergency| Client
```

## Sensor processing and incidents

The async simulation loop generates bounded synthetic readings and persists batches. Validation rejects missing/offline/stale/invalid evidence rather than substituting zero. Bounded rolling features feed separate environmental/vibration Isolation Forests and persistence/corroboration rules. Model scores are uncalibrated outlier scores; rules classify potential fire/coordinated shaking. Explainable risk indexes are demonstration scores. Incident correlation prevents duplicate incidents and supports escalation, acknowledgment and recovery on fresh normal evidence. Acknowledgment does not clear hazards. Historical data is retained subject to documented telemetry/event bounds.

```mermaid
flowchart LR
  Sim[Seeded virtual telemetry] --> Validate[Quality validation]
  Validate --> Features[Rolling features]
  Features --> IF[Environmental and vibration Isolation Forest]
  Features --> Rules[Persistent corroboration rules]
  IF --> Events[Detection events and risk]
  Rules --> Events
  Events --> Incident[Correlated incident lifecycle]
  Incident --> Persist[SQLite and incident WebSocket]
  Incident --> Policy[Hazard-to-edge associations]
```

## Navigation and dynamic emergency routing

Normal `/api/navigation/route` uses geometry-derived NetworkX Dijkstra with shortest/stairs/elevator/step-free preferences. The emergency engine filters a graph copy, excludes ordinary elevators and hard-prohibited edges, adds modeled risk/unknown/congestion costs and compares permitted exit paths. Normal graph state is unchanged. Limited-mobility and step-free profiles use explicit edge policies; no verified upper-floor step-free emergency path/refuge exists, so the engine returns assistance_required. Shaking pauses guidance; recovered shaking requires explicit administrator simulation clearance. Selected locations are manual.

```mermaid
flowchart TD
  Evidence[Incident or override change] --> Refresh[Refresh active emergency sessions]
  Refresh --> Policy[Map hazards and apply profile to graph copy]
  Policy --> Pause{Shaking or assessment pause?}
  Pause -->|Yes| Clear[Withhold route and clear green guidance]
  Pause -->|No| Paths[Weighted Dijkstra to eligible exits]
  Paths --> Allowed{Permitted path exists?}
  Allowed -->|No| Unavailable[Unavailable or assistance_required]
  Allowed -->|Yes| Pick[Choose modeled least-cost permitted path]
  Unavailable --> Version[Version and persist state]
  Pick --> Version
  Clear --> Version
  Version --> Invalid[Broadcast invalidation before replacement update]
  Invalid --> Browser[Browser generation/version guards and route display]
  Browser --> Disconnect[Disconnect clears guidance; reconnect snapshot restores current state]
```

The route-change workflow shown is the prohibited-route case; stable permitted routes use hysteresis (15 modeled meters) and do not necessarily invalidate for every minor cost change. `/ws/emergency` snapshots are scoped by selected session; queues are bounded. Opaque session IDs provide context separation, not authenticated access control.

## Assistant execution

```mermaid
flowchart TD
  Query[Bounded user text and context] --> Parse[Deterministic intent and canonical entities]
  Parse --> Validate[Strict typed tool registry]
  Validate --> Read[Call existing navigation telemetry risk or emergency service]
  Read --> Actions[Allowlisted frontend actions with validated IDs]
  Actions --> UI[Reuse existing scene and controls]
  Validate --> Prepare[Prepare local assistance or persistent session]
  Prepare --> Confirm[Explicit expiring single-use token confirmation]
  Confirm --> Commit[Call existing persistence handler once]
  Commit --> UI
  Validate --> Reject[Clarify or reject unsupported commands]
```

No shell, code evaluation, SQL execution or arbitrary URL tool is exposed. User/assistant transcript text uses textContent. Administrator assistant actions are read-only. Optional loopback Ollama intent classification is unverified live and is not part of the default demo. Conversation state is bounded/in-memory; restart expires it. SQLite emergency records persist.

```mermaid
stateDiagram-v2
  [*] --> Active: persistent qualifying evidence
  Active --> Active: correlated evidence or escalation
  Active --> Acknowledged: operator acknowledgment
  Acknowledged --> Acknowledged: evidence continues
  Active --> Resolved: fresh recovery conditions persist
  Acknowledged --> Resolved: fresh recovery conditions persist
  Resolved --> [*]
```

```mermaid
sequenceDiagram
  participant S as Student
  participant B as Browser / shared twin
  participant A as FastAPI
  participant O as Administrator
  S->>B: Select current location and profile
  B->>A: Start emergency session
  A-->>B: Versioned modeled route
  O->>A: Labeled simulated staircase closure
  A-->>B: Invalidation then route update
  B-->>S: Alternative or explicit no route
  S->>A: Explicit local assistance request
  A-->>O: Stored request in Assistance Center
  O->>A: Acknowledge / resolve local simulation
```

## Scientific and operational boundaries

`backend/evaluation/` runs controlled routing, paired synthetic detection, frozen assistant and sequential HTTP/browser measurements. The application reads saved `evaluation_results/` files; Stage 8.4 does not regenerate the 72 historical artifacts. Dashboard endpoints project actual telemetry and SQLite records with bounded filters/pagination. Three existing WebSockets are shared rather than recreated per page. The frontend uses same-origin REST and WS via a loopback Vite proxy; the demo is production assets served by Vite preview, not hardened public hosting.

Source map: `backend/main.py`, `sensors/`, `detection/`, `navigation/`, `emergency/`, `assistant/`, `dashboard.py`, `evaluation/`; frontend `main.js`, `controlStore.js`, `controlShell.js`, `controlPages.js`, `routeVisualization.js`, `assistantActions.js`. Sources are authoritative for endpoint and lifecycle details. Production needs authentication/authorization, TLS, monitoring, backups, physical validation and institutional response governance.
