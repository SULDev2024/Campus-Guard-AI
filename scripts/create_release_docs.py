"""Assemble release documentation and curated copies; original evidence is read-only."""
from pathlib import Path
import json,shutil,hashlib
R=Path(__file__).resolve().parents[1]; S=R/'submission'; D=R/'data/stage8_4'
def write(name,text): (R/name).write_text(text.strip()+'\n',encoding='utf-8')
write('DEMO_SCRIPT.md',r'''
# CampusGuard AI live demonstration

## Prepare before judges arrive

Use Windows, installed Python 3.12, Node 22 and Chrome or Edge with WebGL enabled. Install dependencies beforehand using README; nothing downloads at demo startup. Plug in power, close unnecessary applications manually, set browser zoom to 100%, use a 1440×900 or larger desktop window and leave hardware acceleration enabled if available. Software-rendered measurements are slower. This is a fictional simulation, not certified emergency guidance.

From the project root:

```powershell
cd F:\CampusGuard-AI
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
```

Open **http://127.0.0.1:5182**. API: http://127.0.0.1:8021. Each start creates a fresh `data/demo/demo-<GUID>.sqlite3`; older files are retained. Check logs under `data/demo/`. Do not run automated scenario tests during the live presentation. Clear/reload the browser page after a restart so old process-local assistant confirmations and student sessions are discarded. Ensure the assistant provider is default deterministic (unset CAMPUSGUARD_ASSISTANT_PROVIDER or set it to deterministic).

## Five-minute standard sequence

| Time | Exact action | Expected result and words to say |
|---|---|---|
| 0:00 | Open Student Navigation. Drag to orbit, right-drag to pan, wheel to zoom. Select All floors / Fit building. | Three modeled floors and 18 classrooms. “This is one fictional campus building with a shared digital twin.” |
| 0:25 | Set the normal route From/current-location selector to Room 101. Open Campus Assistant; submit `Take me from Room 101 to Room 306`. | Actual backend route, arrows, outlined green path, distance/time and vertical transition instructions. Say the explicit source; selecting a room is not indoor positioning. |
| 0:55 | Close assistant, use Show Full Route / Fit Route. | Inspect all involved floors. Normal shortest routing can use the ordinary elevator; this is normal navigation, not evacuation. |
| 1:10 | Switch to Control Center, then Sensor Monitoring. | 90 virtual sensors update, normally about once a second. “These are simulated sensor readings, not installed hardware.” |
| 1:30 | Simulation Lab → fire location Room 203 → Start fire simulation. | Allow 5–30 seconds, up to 90 on a busy machine. Detector requires persistent temperature/smoke evidence. Watch Incident Management and Hazard View. Do not describe scenario activation itself as detection. |
| 2:00 | Switch Student Navigation. Expand emergency section; location Room 306, standard profile; Start Emergency Navigation. | A current modeled emergency route uses an actual staircase. Read which one: `stair-east` = Stair B / East, `stair-west` = Stair A / West. Never assume a fixed choice. |
| 2:25 | Control Center → Simulation Lab → administrator availability control: select the staircase reported by that route, mark unavailable and apply. Then Evacuation Monitoring, select the Room 306 session / show route. | Version increases, old guidance invalidates before replacement, alternative staircase is used. “This closure is an explicit administrator simulation override, separate from fire detection.” |
| 2:55 | Simulation Lab: close the remaining staircase with the same control. Return to Student Navigation. | No available modeled evacuation route; green guidance clears. “The system withholds a path instead of inventing one.” |
| 3:20 | End emergency session. Reset emergency overrides. Set Room 306 and step-free profile; Start Emergency Navigation; Request assistance. | Assistance required, no upper-floor step-free emergency path, no green path. Explicit request stores a LOCAL simulated request. No responder is contacted. |
| 3:50 | Control Center → Assistance Center. | Actual Room 306 request appears. Acknowledge and resolve it for local lifecycle illustration if time permits. |
| 4:10 | Scientific Evaluation. Show routing/prohibited edges, detection and assistant charts. | “Zero prohibited traversals in the tested dynamic snapshots; 48 false outlier positives and five missed outliers; 13 assistant task failures are retained.” |
| 4:40 | End student emergency session. Simulation Lab: reset sensor simulation and emergency overrides. Wait for incident recovery. | Reset is not database deletion. Historical rows remain. Resolve any local assistance. For a guaranteed clean next run, use the stop/start procedure below. |

Room 203 fire + Room 306 evacuation is intentional: classroom evidence does not claim a precisely located stair fire. The simulated fire demonstrates real sensor-based detection; explicit closure demonstrates graph rerouting. A normal route may use an elevator; emergency routing always excludes ordinary elevators. A staircase choice depends on current permitted edges and modeled congestion, so close the reported stair.

## Three-minute short version

0:00–0:35 twin and explicit assistant Room 101 → Room 306; 0:35–1:10 Sensor Monitoring, Room 203 fire and actual incident; 1:10–2:10 Room 306 standard emergency route, close used stair, close remaining stair and show no route; 2:10–2:40 upper-floor step-free request and administrator assistance; 2:40–3:00 one routing chart, limitations, then reset. Start fire early and talk about architecture while evidence accumulates. If detection has not occurred, say it is still waiting; use the verified screenshot backup instead of claiming success. All 18 steps are expanded in the standard sequence.

## Ten-minute detailed version

0–2 min twin, room/floor selection, normal route and normal step-free elevator preference; 2–3 min real telemetry, missing/offline semantics; 3–5 min Room 203 fire, supporting readings, incident acknowledgment and Hazard View; 5–7 min emergency session, used-stair closure, automatic alternative and both-stairs no route; 7–8 min upper-floor step-free and local assistance lifecycle; 8–9 min scientific baselines, sample versus incident metrics and failed assistant cases; 9–10 min architecture, security limitations and reset. Optionally show shaking only after the core sequence: it pauses guidance and requires recovery plus explicit simulated post-shaking clearance. Never rush that recovery during the short demo.

## Reset without deleting data

In-place reset uses existing APIs/UI: end active evacuation sessions, reset sensor simulation, reset emergency overrides, resolve local assistance, wait for active incidents to recover on fresh normal telemetry. If shaking was used, record simulated post-shaking clearance only after shaking stops. Acknowledgment alone does not resolve an incident. This preserves incident/session history. For a deterministic clean start:

```powershell
.\scripts\stop_demo.ps1
.\scripts\start_demo.ps1
```

This retains the previous database and starts a new one. It does not erase user data or the scientific artifacts. A browser refresh is required. The script tracks PID plus process creation time, including the Windows Python worker, and never kills an unrelated port owner.

## Manual startup fallback

Terminal 1, from project root (new GUID database each run):

```powershell
$env:CAMPUSGUARD_SENSOR_DB = Join-Path (Get-Location) ('data/demo/manual-' + [guid]::NewGuid().ToString('N') + '.sqlite3')
$env:CAMPUSGUARD_SENSOR_SEED='701'
$env:CAMPUSGUARD_ASSISTANT_PROVIDER='deterministic'
cd backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8021
```

Terminal 2, from project root:

```powershell
cd frontend
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8021'
node node_modules/vite/bin/vite.js build
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5182 --strictPort --bypass-lock
```

Stop manual servers with Ctrl+C in their own terminals; demo scripts do not own them.

## Troubleshooting and backup

Port occupied: stop your own known server or pass `-BackendPort 8022 -FrontendPort 5183`; use the printed URL. Dependencies missing: use README installation while online beforehand. PowerShell policy blocks scripts: use a permitted terminal policy or exact manual commands; no machine policy changes are made. Build advisory >500 kB is recorded and does not mean failure. Readiness failure: inspect `data/demo/backend-error.log`, `frontend-error.log`, `build.log`; run check_demo. Blank twin: enable WebGL, reload, use Fit building; do not claim 60 FPS. Delayed telemetry: wait for Connected/fresh timestamp; do not mistake stale readings for zero. Missing route: verify correct profile, current incidents, overrides and clearance. Do not lower detection thresholds to speed a demo.

If live recovery takes too long, open `submission/screenshots/INDEX.md`, follow the same sequence using the real captures, show `submission/api-examples/` and `submission/charts/INDEX.md`. Identify screenshots as saved demonstrations and timings as recorded measurements. The backup requires no server/internet. No video is promised; see submission README for actual recording status.
''')
write('SYSTEM_ARCHITECTURE.md',r'''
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
''')
write('PROJECT_DESCRIPTION.md',r'''
# CampusGuard AI project description

## Approximately 50 words

CampusGuard AI is an offline university safety and navigation prototype. An interactive three-floor digital twin combines simulated IoT readings, anomaly detection, incident monitoring and hazard-aware evacuation routing. Students receive modeled directions and accessibility assistance options; administrators inspect live evidence. Reproducible synthetic experiments expose performance, policy compliance and current limitations.

## Approximately 150 words

CampusGuard AI helps demonstrate how a university could connect indoor navigation with timely hazard information. Students and administrators use a shared interactive Three.js model of a fictional three-floor building. Ninety virtual sensors generate temperature, smoke, vibration, air-quality and occupancy readings. A FastAPI backend combines persistent rules with Isolation Forest outlier detection, maintains incidents and computes NetworkX routes.

Normal navigation supports floor transitions and accessibility preferences. Emergency navigation excludes prohibited connections and ordinary elevators, invalidates outdated guidance and returns an explicit no-route state when necessary. Upper-floor step-free limitations lead to a clearly labeled local assistance request rather than an invented accessible exit. A deterministic offline assistant executes bounded application tools.

Reproducible evaluations compare routing policies, synthetic detection, assistant tasks and measured system performance. All failed language cases and experimental limitations are retained. This hackathon MVP uses simulated sensors and local assistance; it is not certified emergency guidance, deployed authentication or actual emergency-service integration.

## Approximately 300 words

CampusGuard AI is a university navigation and safety demonstration that connects an interactive building model with simulated sensor evidence and explainable routing decisions. Its target users are students looking for rooms or accessible routes and campus operators inspecting incidents, telemetry and assistance requests.

Static directions can become unsuitable when modeled connections close. Separate navigation, sensor and management screens can also make it difficult to understand which evidence caused a route change. CampusGuard AI addresses this demonstration problem through one shared Three.js digital twin of a fictional three-floor building with eighteen classrooms. Ninety virtual sensors produce temperature, smoke, vibration, air-quality and occupancy readings. FastAPI coordinates live WebSocket updates, SQLite persistence, rule-based incident detection and separate Isolation Forest anomaly models.

NetworkX routing derives its graph from the same building coordinates used by the visualization. Normal navigation supports stairs, elevators and step-free preferences. Emergency routing filters prohibited edges and ordinary elevators, incorporates explicitly modeled costs, and invalidates guidance before presenting an alternative. If no eligible path remains, it clears the green route and reports unavailability. Because the model has no verified upper-floor step-free emergency connection, accessibility requests lead to local simulated assistance rather than fabricated refuge locations.

A deterministic offline campus assistant calls validated application tools to find rooms, calculate routes and inspect current information. Explicit confirmation is required before assistant-created assistance or evacuation sessions are stored. Administrator pages provide incident management, sensor history, evacuation monitoring, an event timeline and guided simulations.

Scientific evaluation includes controlled routing comparisons, synthetic sample and incident detection, a frozen English assistant dataset and single-machine performance measurements. Failures and slow software rendering are reported openly. The technical contribution is the integration of evidence, graph policy, versioned visualization and accessible failure states in a reproducible prototype. Future implementation requires surveyed geometry, physical sensor validation, institutional response procedures, production security and larger independent evaluations. No real-world emergency safety certification or responder integration is claimed.

## Product reference

Problem: connect indoor wayfinding with changing evidence. Solution: shared geometry, live incident/risk state and versioned hazard-aware routes. Users: students, visitors and campus operators. Stack: vanilla JavaScript, Vite, Three.js, Python 3.12, FastAPI, NetworkX, NumPy, scikit-learn and SQLite. Innovation: integrated stateful workflow and traceable evaluation, not a new graph algorithm. Accessibility: normal step-free options and explicit emergency limitations. Campus contribution: a testable communication/rehearsal prototype. Evidence: FINAL_HACKATHON_RESULTS.md. Limits: synthetic sensors/building, bounded English, software-GPU performance, local assistance and no production auth. Future: surveyed multi-building maps, validated devices, positioning, authenticated roles, institutional procedures, field trials and load testing.
''')
qa=[
('Why is this needed?','It explores connecting indoor wayfinding, changing hazard evidence and operator visibility in one campus workflow. It does not establish field effectiveness.'),
('What is innovative?','The integration of canonical geometry, sensor evidence, versioned emergency routes, explicit accessibility limits and reproducible evaluation. Dijkstra and Isolation Forest are established methods.'),
('Why Three.js?','It supports interactive browser WebGL geometry, floor separation and graph-aligned route visualization in the existing JavaScript client.'),
('Why FastAPI?','Typed Python request validation, REST/WebSockets and direct reuse of NetworkX and scikit-learn fit the prototype.'),
('Why NetworkX?','It offers inspectable graph metadata and weighted shortest-path operations suited to this small fictional building. Scale has not been demonstrated.'),
('How does Dijkstra work?','It expands the lowest known cumulative nonnegative cost until the destination is reached. Here emergency routing compares permitted paths to eligible exits.'),
('How is hazard routing different?','It filters hard-prohibited edges and ordinary elevators, then weights remaining paths with modeled risk, unknown-data and congestion penalties.'),
('How does automatic rerouting work?','Incident/override changes refresh active sessions; prohibited guidance is versioned and invalidated before replacement or no-route updates are broadcast.'),
('What is Isolation Forest?','Random partition trees isolate unusual feature vectors in fewer splits. Its scores indicate outliers, not fire probability or structural safety.'),
('Why combine rules and ML?','Rules encode persistence and corroboration; outlier models flag unusual environmental/vibration patterns. The evaluated rules and hybrid had equal disaster counts, so no hybrid accuracy gain is claimed.'),
('How is simulated fire detected?','Actual generated temperature and smoke evidence feeds persistence/corroboration rules. Selecting a scenario does not directly create an incident.'),
('What happens during shaking?','Coordinated multi-floor vibration pauses guidance. After recovery, explicit simulated clearance is required; this is not a structural inspection.'),
('What if sensors fail?','Offline/stale/missing readings become quality warnings or unknown evidence rather than zero. Conservative graph policy can withhold guidance.'),
('What if the internet disconnects?','The default local server, assets and deterministic assistant work without internet after installation. Loss of the local backend/WS connection clears current guidance and reconnects; distributed offline routing is not implemented.'),
('How is accessibility handled?','Normal routing supports step-free paths. Upper-floor emergency step-free requests return assistance_required because the model lacks a verified connection/refuge.'),
('Why exclude elevators in emergencies?','The MVP has no verified evacuation elevator policy/infrastructure, so ordinary elevators are excluded from emergency routes.'),
('What if no route exists?','Green geometry is cleared and an explicit unavailable or assistance-required result is shown; normal shortest-path fallback is not used.'),
('Does the assistant use an LLM?','The verified default is deterministic intent/entity parsing and typed tools. Optional Ollama live integration was not tested and is not a verified capability.'),
('How does it execute actions?','A fixed backend tool registry calls existing services; the browser validates allowlisted visual actions. Persistent assistant writes require an expiring single-use confirmation token.'),
('Are these actual sensors?','No. All 90 sensors and the building are simulated. Real hardware integration needs calibration, fault handling and field validation.'),
('How were results obtained?','Stage 8.2 uses 19 routing families, 324 source/scenario pairs, three detection seeds, 36 temporal sequences and 111 frozen assistant requests. CSV/JSON and methodology are preserved.'),
('What failed?','There were 48 false-positive and five false-negative sample outlier predictions, 13 failed assistant tasks, software-GPU frame rates below interactive targets and a larger JS payload after refinement.'),
('Can it scale across a university?','That is untested. Multi-building data modeling, concurrency, authorization, telemetry throughput and hardware rendering need explicit scale experiments.'),
('How could a university implement it?','Survey geometry and accessible connections, validate devices and rules, agree institutional procedures, add authenticated roles/TLS/monitoring, then conduct supervised usability and field trials.'),
('What personal data is collected?','Demo locations are manually selected; telemetry is synthetic and there is no indoor tracking. Assistant text and optional assistance messages may contain user-entered information, so avoid personal data in demos.'),
('Is it secure?','Stage 8.4 performs a basic source/package review, not a professional audit. Strict models, parameterized SQLite and allowlisted tools help, but public deployment is not appropriate as-is.'),
('Does administrator login exist?','No. The mode switch is not authorization; existing management APIs lack production authentication/authorization.'),
('What does it cost?','No paid API is required for the default local demo. Production costs depend on devices, surveyed maps, hosting, maintenance and staffing; no measured total-cost estimate is available.'),
('What are the main limits?','One fictional geometry, synthetic distributions, bounded English, no positioning/real dispatch, no verified upper-floor accessible emergency path, limited sample sizes and slow software rendering.'),
('What is next?','Independent datasets, surveyed buildings, validated sensors, authenticated deployments, field usability/accessibility studies and load testing—not unverified emergency deployment.'),
('Does zero prohibited traversal mean safe evacuation?','No. It establishes modeled edge-policy compliance in the tested snapshots, not real-world safety or reduced injuries.'),
('Is detection F1 disaster accuracy?','No. Pooled 0.9692 F1 concerns 3,240 synthetic outlier vectors. Incident evaluation separately detected nine constructed onsets; rules and hybrid tied.'),
('How fast is it?','Historical Stage 8.2 emergency HTTP mean was 75.35 ms across 20 sequential loopback calls. Stage 8.3 normal software-GPU rendering was 9.59 FPS. Stage 8.4 reports a separate fresh verification; no 60 FPS or scale claim.'),
('Can the assistant ignore restrictions?','It cannot modify hazard controls and uses the same emergency engine. Some held-out unsupported requests were misclassified, so failures are retained. Explicit normal navigation remains distinct from emergency guidance.'),
('Are assistance requests dispatched?','No. They are local SQLite simulation records shown in the administrator interface. No responder or emergency service is contacted.'),
('How do you reset reproducibly?','Stop only tracked demo processes and start again. A new GUID database is created while old history and all scientific results are retained.'),
]
write('JUDGES_QA.md','# Judges’ questions and answers\n\nSources: SYSTEM_ARCHITECTURE.md, EVALUATION_REPORT.md, FINAL_HACKATHON_RESULTS.md and SECURITY_REVIEW.md.\n\n'+'\n\n'.join(f'## {i}. {q}\n\n{a}' for i,(q,a) in enumerate(qa,1)))
slides=[
('CampusGuard AI','Evidence-aware campus navigation and safety simulation. Offline hackathon MVP.','student-desktop','“We connect a shared building model with current simulated evidence and explicit routing limits.”','PROJECT_DESCRIPTION.md'),
('The campus problem','Indoor routes and hazard information can be fragmented. Accessibility needs explicit handling.','digital-twin','“We are demonstrating the workflow, not claiming field emergency effectiveness.”','SYSTEM_ARCHITECTURE.md'),
('One connected solution','Student Navigation and Control Center share geometry, telemetry and routing services.','control-center','“Both interfaces use the same state and one renderer.”','SYSTEM_ARCHITECTURE.md'),
('Main innovation','Versioned guidance links evidence to permitted graph connections. No-route is a valid outcome.','dynamic-rerouting','“The contribution is traceable integration rather than a new shortest-path algorithm.”','backend/emergency/service.py'),
('System architecture','Three.js + REST/WebSockets + FastAPI + NetworkX + SQLite. Deterministic assistant tools.','architecture','“There is no required cloud service or paid model.”','SYSTEM_ARCHITECTURE.md'),
('Digital twin and virtual IoT','Three floors, eighteen classrooms, ninety simulated sensors. Normal multi-floor directions.','sensor-monitoring','“Locations are selected manually; we do not track occupants.”','frontend/src/data/building.json'),
('Detection evidence','Synthetic outlier P/R/F1: 0.9456 / 0.9940 / 0.9692. Incident experiment: rules and hybrid both 9/9.','detection_metrics','“These are different tasks. Forty-eight false positives and five misses remain in the outlier data.”','evaluation_results/raw/detection_results.json'),
('Dynamic emergency evacuation','Shortest/static/dynamic prohibited traversals: 2240 / 1200 / 0. Ten ordered invalidations; five alternatives.','prohibited_edges','“These are repeated modeled snapshots, not real evacuations. We withhold unavailable paths.”','evaluation_results/raw/routing_results.csv'),
('Accessibility and inclusion','Normal step-free preferences. Upper-floor emergency limitation → local assistance request.','assistance-center','“No verified upper-floor step-free path exists in this model. No responder is contacted.”','backend/emergency/accessibility.py'),
('Scientific evaluation and failures','111 assistant cases: 100 intent, 98 exact tasks. 133 backend tests. Software rendering remains slow.','assistant_tasks','“All thirteen task failures are available. The measured limits are part of the result.”','FINAL_HACKATHON_RESULTS.md'),
('Practical implementation and future','Reproducible offline startup and curated evidence. Next: surveyed maps, real sensors, auth and independent field evaluation.','rendering-comparison','“The default demo needs no paid API. Production security and physical validation remain future work.”','STAGE8_4_REPORT.md'),
('Conclusion','A working, testable campus simulation linking evidence, routes and accessible failure states.','no-route','“We can explain why guidance changes, show the evidence and state when the model cannot offer a path.”','DEMO_SCRIPT.md'),
]
parts=['# Pitch content — 12 slides\n\nContent only; no PowerPoint created. Keep synthetic and local-only labels visible.']
for i,(title,content,visual,notes,source) in enumerate(slides,1):
    if visual=='architecture':path='SYSTEM_ARCHITECTURE.md (complete-system Mermaid diagram)'
    elif (R/f'evaluation_results/charts/{visual}.png').exists():path=f'submission/charts/{visual}.png'
    elif visual=='rendering-comparison':path='submission/charts/rendering-comparison.png'
    else:path=f'submission/screenshots/{visual}.png'
    parts.append(f'## {i}. {title}\n\n{content}\n\nVisual: `{path}`.\n\nSpeaking notes: {notes}\n\nEvidence: `{source}`.')
write('PITCH_CONTENT.md','\n\n'.join(parts))
write('SECURITY_REVIEW.md',r'''
# Basic MVP security and privacy review

Scope: local source inspection, existing validation/security regressions and curated-package scanning. This is not a penetration test, professional audit, dependency vulnerability certification or production approval. No internet vulnerability lookup is needed to state observed local properties; package vulnerabilities are not claimed absent.

| Area | Observed implementation | Remaining boundary |
|---|---|---|
| Inputs | Pydantic bounds/enums; strict assistant models forbid extra fields; canonical location validation; bounded history/pagination | No general public abuse/rate-limit protection or authenticated roles |
| Assistant | Fixed typed tools; frontend action allowlist; no shell/eval/SQL/URL tools; transcript uses textContent | Deterministic parser has documented failed/misclassified utterances |
| Confirmation | Conversation/action-bound expiring single-use token, explicit button before assistant persistence | Native management APIs remain directly callable locally |
| Session context | Opaque bounded assistant IDs; scoped emergency WS; generation/version guards; isolation regressions | IDs are capability-like context identifiers, not identity/access authorization; APIs are unauthenticated |
| SQLite | Values use parameterized queries; fixed/validated filter construction; bounded retained histories | Local DB files are not encrypted; file permissions/backups need production policy |
| Privacy | Synthetic telemetry; manual room selection, no positioning; no required names/accounts | Free-text assistance/transcript could contain volunteered personal data; use fictional text only |
| Network | New scripts bind 127.0.0.1; same-origin Vite REST/WS proxy; deterministic default requires no external call | Vite preview and Uvicorn are local demo servers; no production TLS/auth/CSRF/origin-hardening guarantee |
| Configuration | Project-local database and pinned Python requirements; lockfile frontend installation; no model downloads | Optional Ollama is not live-verified; disable for default demonstration |
| Submission | Explicit source allowlist and curated documentation/screenshots/charts/JSON; no environment files, keys, databases, venv or node_modules | Scan results cover this package, not all machine files or all possible secret formats |

Inspected: backend/assistant/{models,service,tools,providers}.py; frontend/src/modules/assistant{,Actions}.js; backend/{sensors,detection,emergency}/storage.py; backend/emergency/service.py; dashboard.py; scripts/*.ps1. Existing tests exercise malformed inputs, unsupported tools/actions, confirmation replay and cross-session protection. Optional provider restricts loopback, redirects/proxies and output schemas; no live model claim is made.

Production authentication and authorization are outside the MVP. Before shared/public deployment add real user/role controls, WS authorization, TLS, origin/CSRF and abuse protections, secret management, logging/retention governance, dependency review, backups and independent assessment. Do not expose the demo ports publicly. No actual emergency-service integration exists.
''')
print('Core documentation created.')
