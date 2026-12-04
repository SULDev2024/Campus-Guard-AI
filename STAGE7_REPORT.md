# Stage 7 — Smart Campus Emergency Control Center

## Implemented architecture

The existing Vite/vanilla JavaScript application now has a shared light application shell, a simplified Student Navigation interface and an Administrator Emergency Control Center. This extends the existing project; Three.js building geometry, navigation, detection, emergency restrictions and the original scene remain shared. Switching interfaces is a demonstration selector, not authentication or authorization.

Student Navigation provides room search, manually selected origin/destination, normal navigation preferences, full multi-floor Route View, floor controls, emergency navigation and local simulated assistance. Emergency controls are in a native collapsible section; persistent incident banners remain visible and open emergency controls when applicable. Mobile uses a keyboard-accessible navigation-controls toggle. Simulation and detailed management tools are hidden from the student interface.

Administrator pages are lazy-loaded: overview, sensor monitoring, incident management, evacuation monitoring, assistance, analytics, timeline and Simulation Lab. A single existing renderer is moved into the new layout, not recreated. Summary cards and floor/exit panels surround the digital twin. Administrators can inspect rooms, focus floors, toggle normal/sensor/hazard/evacuation views and show one selected session route. Selected-session guidance clears when its stream is disconnected or its state must be reassessed. Room inspection uses live sensor/risk state rather than a frozen click-time reading.

`controlStore.js` projects the existing sensor, incident and emergency streams into shared state. It does not create additional sockets. An in-flight guard and 2.5-second refresh throttle coalesce snapshot refreshes, with a five-second fallback. The overview includes telemetry and snapshot timestamps; disconnected/stale data is explicitly labeled. Page subscriptions and timers are disposed on navigation. Notifications use incident/status/version keys for deduplication and can be dismissed without altering incidents. Persistent emergency banners remain independent of dismissible notifications.

## Dashboard data sources

| Value | Source |
|---|---|
| Registered/online/offline or stale sensors | Existing sensor registry and live snapshot availability |
| Active incidents | Existing incident manager, excluding resolved incidents |
| High/critical locations | Existing location risk assessments |
| Occupancy | Fresh room occupancy readings, grouped by canonical floor |
| Available modeled exits | Existing emergency hazard-to-edge associations and restrictions |
| Active evacuation sessions | Existing emergency sessions, with bounded monitoring responses |
| Pending assistance | SQLite request statuses, aggregated independently of the bounded history list |
| Floor summaries | Canonical building floor IDs, associated sensors, risks, incidents and assistance |
| Exit assignments | Active session selected destinations |

An incomplete occupancy floor is `null`/Unknown, with known partial occupancy and coverage separately available. Unknown occupants are not treated as zero. Exits are described as available in the model, never guaranteed safe. Selected locations are manual, not indoor tracking. A calculated route does not establish that an occupant has moved or evacuated.

## APIs

All new routes are read-only projections; existing mutation APIs retain incident, assistance and emergency lifecycle behavior.

- `GET /api/dashboard/overview` — timestamped aggregate snapshot, floor/exit summaries, scenario and explicit override state.
- `GET /api/dashboard/sessions?limit=50&offset=0` — active session summaries; omits full route geometry/restriction payloads. A selected session is fetched through the existing `/api/emergency/sessions/{id}` endpoint.
- `GET /api/dashboard/incidents` — bounded historical register with status, severity, incident type, floor ID, location ID and `since`/`until` datetime filters.
- `GET /api/dashboard/events?limit=50&offset=0&category=incident|route|assistance|override` — stored timeline with category filtering and pagination.
- `GET /api/dashboard/analytics` — retained history aggregates and the recorded synthetic evaluation artifact.

Limits are validated from 1 through 100 and offsets are nonnegative. Invalid floors/locations return 404. Invalid time ranges return 422. No new control-center WebSocket is required; existing `/ws/sensors`, `/ws/incidents`, and the scoped `/ws/emergency` remain in use. Acknowledgment does not resolve incidents or lift hazard restrictions. Assistance acknowledgment and resolution use the existing local endpoints, with each status transition now recorded.

## Analytics and history methodology

Incidents by type/severity count retained SQLite incident records. Acknowledgment mean is the average actual stored acknowledgment timestamp minus detection timestamp, over records with acknowledgment timestamps; it is unavailable when no samples exist. Incident rows/history retain detection, update and acknowledgment times.

Route metrics cover the latest 500 stored session calculation snapshots. Recalculations have version greater than one; invalidations have an invalidation reason; unavailable results have status `unavailable`. Ending a session does not create another route calculation. Timed calculations record measured execution duration in milliseconds; old records without duration are excluded from timing means. These are modeled routing computation times, not human evacuation times.

Sensor availability is the percentage of stored observations marked online per UTC observation minute, over the last 60 populated minutes. New `readings.observed_at` records ingestion time independently from the sensor's last successful reading timestamp. This prevents offline observations from being plotted at an old successful-reading time. Existing online rows can use their reading timestamp; legacy offline rows with no observation timestamp are excluded rather than assigned invented times. This is observed sample availability, not independently measured hardware uptime. Missing observations are not assumed online.

Sensor charts use a lightweight SVG implementation. Temperature, simulated smoke index, acceleration, CO₂ and occupancy are inspected independently with their own units. Histories are bounded to 120 points; missing/offline values are gaps. Live updates change the SVG path rather than recreate chart instances. Analytics location charts fetch bounded real histories. Empty datasets show explicit empty states. Current occupancy by floor remains a current sensor estimate, separate from historical incident counts.

The model section reads `backend/detection/evaluation_run.json`: precision 0.9588, recall 0.9964, F1 0.9772 and false-positive rate 0.015 from 1,080 synthetic observations. These are recorded synthetic evaluation results, not operational real-world accuracy. The evaluation was not rerun or represented as a deployment certification.

Timeline entries are stored incident lifecycle events and new route/assistance/override audit records. No past control events are fabricated. Control events are retained to 5,000 entries; timeline queries are bounded and paginated. Existing older assistance records do not acquire invented historical transitions.

## Files and structure

New:

```text
backend/dashboard.py
backend/tests/test_dashboard.py
frontend/src/modules/controlStore.js
frontend/src/modules/controlShell.js
frontend/src/modules/controlPages.js
frontend/src/modules/controlCenter.css
frontend/inspect-stage7.mjs
frontend/verify-stage7.mjs
frontend/verify-stage7-session-isolation.mjs
STAGE7_REPORT.md
screenshots/stage7-*.png
screenshots/stage7-browser-results.json
```

Modified: `backend/main.py`, `backend/emergency/service.py`, `backend/emergency/storage.py`, `backend/sensors/storage.py`, `frontend/src/main.js`, `frontend/src/modules/sensors.js`, `frontend/src/modules/detection.js`, `frontend/src/modules/scene.js`, `frontend/src/modules/routeVisualization.js`, and `README.md`.

No React/framework migration, physical hardware, paid API, chatbot, actual dispatch or structural-safety claims were introduced. The graph, canonical `building.json`, and hazard routing policies remain shared.

## Performance and accessibility

Administrator code is a separate dynamic chunk. SVG charts add no charting-library dependency. The existing renderer is reused; rendering is capped at 30 fps and suspended when the twin is off-screen or the document is hidden. Overview DOM updates are skipped when the aggregate snapshot has not changed. Exit markers are reused unless availability changes. Selected session paths are not rebuilt for an unchanged version. Controls use native buttons/forms/details, labels, visible keyboard focus, text plus color status tags and reduced-motion CSS.

The Three.js entry bundle still exceeds Vite's 500 kB advisory. This stage reduces rendering work and defers administrator code; it does not claim that the advisory has disappeared. Exact final build sizes and final verification results are recorded below after running the checks.

### Executed build and backend checks

All **76 backend tests passed**: the existing 60 plus 16 control-center tests. Coverage includes aggregation, active/resolved distinction, floor summaries, unknown occupancy, online/offline/stale counts, exit restrictions, assistance resolution and stored transitions, pagination bounds, event history, availability observation timestamps, route metrics, empty analytics, pending totals beyond a 100-row history page and active session restoration behind ended-session history. Active state restoration now reads active records independently from bounded historical lists. Python `compileall` passed.

`npm run build` passed. Actual emitted sizes (Vite decimal kB):

| Artifact | Raw | Gzip |
|---|---:|---:|
| `index.html` | 0.86 kB | 0.46 kB |
| `index-DmZtNyig.css` | 48.88 kB | 10.81 kB |
| `controlPages-D-xCdfiC.js` (lazy administrator views) | 22.52 kB | 7.42 kB |
| `index-CTxa6zFQ.js` (shared application and Three.js) | 694.93 kB | 174.71 kB |

The main chunk remains above 500 kB; the new functionality increases total source size. No bundle-size reduction or removal of Vite's advisory is claimed.

### Browser verification

Project-local Playwright with installed Chrome drove fresh instances on ports 8017 and 5177, with isolated SQLite state. `screenshots/stage7-browser-results.json` records assertions and captured browser errors. The successful run verified:

- Student rendering, administrator rendering, interface switching and shared scene state.
- Dashboard totals against the exact timestamped backend response used by the UI.
- Floor summary focus, classroom search/inspection and live telemetry updates.
- Temperature, smoke index, CO₂, occupancy and acceleration historical charts.
- Sensor fire through Simulation Lab, dashboard incident updates and Hazard View.
- Incident evidence, acknowledgment and stored lifecycle history.
- Emergency route creation, staircase closure, immediate invalidation/replacement and selected-session monitoring.
- No-route state when both staircases are unavailable.
- Administrator assistance display, acknowledgment and local resolution.
- Actual stored analytics and separately labeled synthetic model evaluation.
- Timeline rendering, bounded API query validation, and existing emergency socket reconnect/resynchronization.
- Student mobile navigation-panel toggle, classroom search, resizing and no horizontal overflow.
- Actual right-button panning changed the OrbitControls target. The unrelated floor material opacity ratio was asserted at 0.12 while all route/context floors stayed visible.

Panning and transparency were exercised on the actual renderer and reviewed in screenshots; these are not merely unexecuted manual instructions carried over from Stage 6. No human assistive-technology audit or exhaustive pixel comparison is claimed.

A separate multi-session browser test passed: the administrator's selected Room 106 route survives updates for a different student Room 306 session, and returning to Student Navigation restores that student's authoritative route. Result: `screenshots/stage7-session-isolation-results.json`. `data/stage7-api-snapshot.json` contains actual overview/analytics responses captured from the running API. The renderer preserves its drawing buffer and redraws immediately on resize so full-page captures retain real WebGL geometry while off-screen rendering is suspended.

All ten requested screenshots are saved:

```text
screenshots/stage7-student-navigation.png
screenshots/stage7-control-center.png
screenshots/stage7-live-hazard-monitoring.png
screenshots/stage7-sensor-analytics.png
screenshots/stage7-incident-management.png
screenshots/stage7-evacuation-monitoring.png
screenshots/stage7-assistance-center.png
screenshots/stage7-simulation-lab.png
screenshots/stage7-analytics.png
screenshots/stage7-mobile-student-view.png
```

Screenshots show working synthetic telemetry, routes and actual stored simulation records. Earlier failed verification attempts exposed and helped correct a layout specificity conflict, a Fetch `Response.ok` property mistake, and test selectors matching hidden legacy controls. The final result JSON, rather than an old failure screenshot, is the authoritative browser outcome.

## Startup and verification

Terminal 1:

```powershell
cd F:\CampusGuard-AI\backend
$env:CAMPUSGUARD_SENSOR_DB='F:\CampusGuard-AI\data\stage7-local.sqlite3'
$env:CAMPUSGUARD_SENSOR_SEED='42'
python -m uvicorn main:app --host 127.0.0.1 --port 8017
```

Terminal 2:

```powershell
cd F:\CampusGuard-AI\frontend
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8017'
npm run dev -- --host 127.0.0.1 --port 5177 --strictPort --bypass-lock
```

The bypass-lock flag permits a dedicated verification instance alongside an existing project Vite process; it does not terminate that process. URL: **http://127.0.0.1:5177**. The backend is **http://127.0.0.1:8017**, with OpenAPI at `/docs`.

```powershell
cd F:\CampusGuard-AI\backend
python -m unittest discover -s tests -v
python -m compileall -q dashboard.py main.py emergency sensors detection navigation tests
cd ..\frontend
npm run build
node verify-stage7.mjs
node verify-stage7-session-isolation.mjs
```

The browser script uses project-local Playwright and installed Chrome. It changes real simulation state; run against an isolated database, not a valuable session. No unrelated processes are terminated. All new verification artifacts remain in the project workspace.

## Remaining limitations

This is a fictional local demonstration. Production authentication, authorization, deployment hardening, multi-building tenancy and real response integration remain outside the MVP. The interface switch provides no security boundary. The building has no verified upper-floor step-free emergency path or refuge; ordinary elevators remain excluded and assistance remains a local simulation. Congestion and occupancy are modeled demand, not measured crowd motion.

Historical plots and averages depend on retained real simulation records. Sparse history produces sparse plots/empty states, not invented trends. Availability is sample-based and does not fill missing telemetry. Route timing excludes untimed older records. Timeline retention and query/page limits are disclosed above. Desktop is the primary administrator layout; mobile prioritizes student navigation. No exhaustive assistive-technology or real emergency usability study is claimed.

Large simultaneous hazard scenarios can produce dense map labels; view/floor controls help isolate the relevant area. On resource-constrained machines, software rendering and model processing can delay telemetry enough to trigger stale/incomplete status. These states are surfaced rather than converted to zero occupancy or fabricated current readings. The main bundle-size advisory remains as reported above.
