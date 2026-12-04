# Stage 6 implementation and verification

The existing Stage 6 scaffold was completed in place. Normal navigation remains separate. Emergency routes use the canonical multi-floor graph, exclude prohibited connections and ordinary elevators, recalculate when restrictions change, and explicitly return no-route or assistance-required states. This is a fictional hackathon simulation, not certified emergency guidance.

## Stage 5 stabilization

Fresh `DetectionService` instances, seed 42, isolated temporary databases inside the project, 180 normal ticks with exactly one modeled second between telemetry samples, followed by separate 12-tick scenario runs. The one-second telemetry clock matters: an initial accelerated experiment used subsecond timestamps and produced artificial rate-of-change alarms; that invalid experiment is retained as `backend/stage5-invalid-fast-clock.json` and is not a normal-operation result.

| Normal operation | Before stabilization | After stabilization |
|---|---:|---:|
| Environmental anomaly event observations / new incidents | 0 / 0 | 0 / 0 |
| Occupancy anomaly event observations / new incidents | 0 / 0 | 0 / 0 |
| Fire event observations / new incidents | 0 / 0 | 0 / 0 |
| Shaking event observations / new incidents | 0 / 0 | 0 / 0 |

Results are saved in `backend/stage5-before.json` and `backend/stage5-after.json`. These contain new in-memory incidents from fresh instances, not historical database totals. Active counts are separately recorded and exclude resolved incidents.

After stabilization:

- Fire: 77 repeated evidence observations, seven distinct location-specific fire incidents, all seven active at the end. Six environmental anomaly incidents also arose from the synthetic fire readings; five remained active. This is corroborating synthetic evidence under the existing geometric spread model, not seven separate fires and not a reason to suppress real evidence.
- Coordinated shaking: nine event observations, one new active shaking incident, no fire.
- Offline smoke sensor: 12 data-quality warning observations, one new sensor-failure incident, no fire or shaking.
- Persistent CO₂ at 3500 ppm: ten air-quality observations, one incident.
- Persistent temperature 31°C, smoke index 11 and CO₂ 2200: ten environmental model observations and ten air-quality rule observations, one incident of each kind, no fire.
- Existing persistent near-capacity occupancy, fire escalation, shaking coordination, outage and incident-resolution regression tests pass.

Fixes preserve normal sensor baselines across scenario transitions, so unrelated sensors do not jump when a scenario is selected; direct fire selection now resolves its canonical smoke sensor. Persistence counters reset when qualifying evidence ends instead of continuing to emit events while a large counter decays. Fire thresholds and the existing simulated spread were not weakened. No unrelated process was terminated. Previously reported synthetic model metrics were not rerun or promoted to real-world accuracy claims.

## Architecture, mapping and costs

`backend/emergency/` contains configuration, accessibility policy, hazard mapping, a filtered graph policy, weighted Dijkstra, SQLite persistence, and REST/session/WebSocket orchestration. API models and routes live in `service.py`. The detailed project structure and all endpoint payloads are documented in README.

Mapping uses endpoint `associated_element_id`, connection type, canonical location IDs, incident severity/status and sensor quality. Classroom incidents close room access/doorway; their corridor branch does not establish a hazard across the main corridor. Common corridor evidence applies to its explicitly modeled corridor location. Stair and exit closures match actual IDs: `stair-west`, `stair-east`, `exit-west`, `exit-east`. The strongest incident wins. Sensor failure and room occupancy do not become fire incidents. Associations expose endpoints, geometry metadata, location, risk, availability, reason, supporting incident, quality and update timestamp.

High/critical hazards and unavailable/degraded evidence exclude associated edges. Uninstrumented unknown edges receive an explicit 35-equivalent-meter conservative penalty and reported limitations. Warnings add 18 equivalent meters. Congestion adds up to 24 per edge. Occupancy demand is allocated along existing same-floor graph paths to the nearest stair approach at a demonstration capacity of 60 people; administrator congestion inputs are separately labeled. None of these weights is an injury probability, observed corridor crowd density or a calibrated evacuation delay. Distance uses physical graph meters; estimated time uses 1 m/s walking and 0.72 m/s stairs. Routes to both eligible exits are compared; alternative exit routes are returned.

The original graph is never mutated. Accessibility profiles are standard, limited mobility, step-free and assistance required. No upper-floor verified step-free emergency connection/refuge exists in the building data. Ordinary elevators are excluded. Upper-floor step-free requests therefore return assistance required; ground-floor step-free paths use existing graph connectivity.

Session versions and request-generation guards prevent older responses from replacing newer routes. The browser clears green guidance on invalidation/disconnection and restores state from a scoped WebSocket snapshot on reconnect. Queues are bounded. Shaking pauses guidance, resolved shaking history still requires administrator simulation clearance, and simultaneous fire/shaking requires authorized guidance. Manual location changes never imply physical movement. Assistance is local SQLite simulation only, with requested/acknowledged/resolved states.

## Changed files

Created:

- `backend/verify_stage5.py`, `backend/verify_stage6_api.py`
- `backend/tests/test_emergency_regression.py`
- `frontend/verify-stage6.mjs`
- `STAGE6_REPORT.md` and verification JSON/screenshot artifacts

Modified existing implementation:

- `backend/main.py`
- `backend/sensors/simulator.py`
- `backend/detection/rules.py`, `backend/detection/service.py`
- `backend/emergency/config.py`, `graph_policy.py`, `hazard_mapper.py`, `router.py`, `service.py`, `storage.py`
- `backend/tests/test_detection.py`, `backend/tests/test_emergency.py`
- `frontend/src/main.js`, `frontend/src/style.css`, `frontend/src/modules/routeVisualization.js`
- `frontend/index.html`, `frontend/package.json`, `frontend/package-lock.json`
- `README.md`

The existing erroneous staircase test IDs were corrected to canonical building IDs. They previously exercised no actual closure.

## Validation artifacts

Backend: 60 tests pass, including all existing sensor/detection/navigation tests, emergency regression coverage, permitted-edge graph invariants, version stability, invalidation ordering, data loss, assistance lifecycle, congestion and SQLite behavior. Python compilation passes. Frontend production build passes, with Vite's advisory about a minified bundle over 500 kB.

`screenshots/browser-results.json` records the actual latest browser assertions and any errors. `data/stage6-api-examples.json` contains full actual route, recalculation WebSocket, no-route, accessibility and assistance response examples from the isolated server. These are executable verification artifacts, not fabricated illustrative responses.

Actual browser result: nine scenario groups passed, with `errors: []`, using fresh backend port 8016, frontend port 5176, a dedicated SQLite database and installed Chrome through Playwright. Verified normal navigation; staircase closure and automatic alternative route; both stairs/no route; step-free assistance; sensor shaking; assessment/clearance; actual emergency socket close and reconnect snapshot recovery; sensor fire/Hazard View; camera drag/zoom/resize and reset/end. A separate delayed-response browser test passed: an older Room 306 response did not replace the newer Room 106 selection, and a live manual update recalculated to Room 206. Its result is `screenshots/stale-response-results.json`. Individual exit closures also passed against the running REST API.

All eight requested screenshots exist:

- `screenshots/stage6-emergency-mode.png`
- `screenshots/stage6-fire-evacuation.png`
- `screenshots/stage6-multifloor-evacuation.png`
- `screenshots/stage6-alternative-route.png`
- `screenshots/stage6-blocked-staircase.png`
- `screenshots/stage6-no-available-route.png`
- `screenshots/stage6-accessibility-assistance.png`
- `screenshots/stage6-earthquake-response.png`

The normal-mode snapshot and multi-floor/fire screenshots were visually inspected. They show outlined green guidance, arrows, current-location labels, vertical stair transitions and hazard labels. Orbit/zoom/resize were automated; right-button panning and quantitative transparency/material assertions remain manual checks. No claim is made that every interaction or pixel was automatically verified.

### Actual response excerpts

Selected fields from `POST /api/emergency/route` (complete geometry, alternatives and restrictions are in the JSON artifact):

```json
{
  "sourceId": "room-306",
  "destinationId": "exit-east",
  "totalDistanceM": 28.4,
  "estimatedTravelTimeSeconds": 34,
  "modeledCostM": 198.8,
  "riskPenaltyM": 140.0,
  "congestionPenaltyM": 30.4,
  "staircasesUsed": ["stair-east"],
  "floorsInvolved": ["floor-3", "floor-2", "floor-1"]
}
```

The current geometry normally prefers the East Staircase for Room 306. West Staircase routing is available when East is closed; tests cover both directions rather than hardcoding an arbitrary preferred staircase.

Actual recalculation message fields, following a separate `route_invalidated` message:

```json
{
  "type": "route_update",
  "sessionId": "evac-8842fede2990",
  "previousVersion": 1,
  "routeVersion": 2,
  "invalidated": true,
  "reason": "administrator_simulation_override",
  "status": "available",
  "timestamp": "2026-12-02T13:14:11.458727+00:00"
}
```

No-route response fields with both staircases closed:

```json
{
  "status": "unavailable",
  "available": false,
  "sourceId": "room-306",
  "message": "No available modeled evacuation route. Follow authorized emergency personnel and established emergency procedures."
}
```

Upper-floor accessibility response fields:

```json
{
  "status": "assistance_required",
  "available": false,
  "sourceId": "room-306",
  "message": "The modeled building has no verified step-free emergency connection from this upper floor; ordinary elevators are excluded.",
  "assistanceRecommended": true,
  "routes": []
}
```

The actual local assistance request ID was `assist-ee43d4090dec`, with selected location `room-306`, requirement `Step-free evacuation assistance`, status `requested` and `simulationOnly: true`. No responder was contacted. Timestamps in wire examples are UTC; screenshot display times use the browser's local timezone.

## Limitations and manual verification

The local simulation has no production authentication, verified structural/accessibility survey, real sensors, indoor positioning, real-time crowd tracking, rescue dispatch or real emergency-service integration. Ordinary elevators remain unavailable to emergency routing. A central corridor sensor cannot precisely identify a fire next to one staircase; the A/B demonstration combines sensor fire with an explicitly labeled administrator closure of that stair approach. There are no fabricated accessible refuges or upper-floor accessible exits.

The selected route minimizes modeled cost among permitted graph paths; it is not guaranteed safe. Synthetic model evaluation is not real-world emergency accuracy. Available unknown/ uninstrumented edges are explicitly penalized and disclosed; genuinely unavailable location evidence can prevent routing. Assistance requests are visible only in this local demonstration.

For manual checks beyond automated assertions: rotate, right-drag pan, zoom and resize; inspect the outlined green route, arrows and vertical transitions across all involved floors; choose a ground-floor route and verify unrelated floors fade; activate Hazard View during fire; close each exit and each stair in turn; test manual location updates; close both stairs for no route; select upper-floor step-free and acknowledge/resolve assistance; start shaking, reset telemetry, wait for incident recovery, and record simulated inspection clearance. Reset sensor simulation and overrides separately and end the emergency session. Do not interpret normal readings or the clearance control as structural safety findings.

## Startup

Terminal 1:

```powershell
cd F:\CampusGuard-AI\backend
$env:CAMPUSGUARD_SENSOR_DB='F:\CampusGuard-AI\data\stage6-local.sqlite3'
$env:CAMPUSGUARD_SENSOR_SEED='42'
python -m uvicorn main:app --host 127.0.0.1 --port 8016
```

Terminal 2:

```powershell
cd F:\CampusGuard-AI\frontend
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8016'
npm run dev -- --host 127.0.0.1 --port 5176 --strictPort
```

Open `http://127.0.0.1:5176`. Full verification commands and simulation controls are in README. The work stops at Stage 6.
