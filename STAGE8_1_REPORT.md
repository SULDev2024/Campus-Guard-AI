# Stage 8.1 — Intelligent Campus Assistant

## Summary and architecture

The existing application now has an offline-first, collapsible Campus Assistant for Student Navigation and a read-only entry point in the Control Center. It finds rooms, selects floors, previews real routes, reads actual simulated telemetry/occupancy/risk/incidents/exits, explains current emergency route restrictions, and prepares explicitly confirmed local assistance or persistent evacuation sessions. It is an application tool assistant, not a generic chatbot or a claimed large language model.

The existing Three.js renderer, building data, normal routing service, emergency graph policy, detection engine, incident manager and SQLite services remain shared. No graph, detector, disaster threshold or emergency clearance policy was duplicated or replaced. No additional WebSocket is opened for the assistant; previews listen to existing application events.

```text
backend/assistant/
  models.py       bounded requests, conversation context and response/action schemas
  entities.py     canonical room/floor extraction and explicit source/destination references
  intents.py      deterministic intent definitions and unsupported-operation guard
  tools.py        fixed typed registry over existing application services
  service.py      isolated bounded conversations, clarification and confirmation gates
  providers.py    optional loopback-only Ollama intent interpretation and fallback
  routes.py       assistant REST endpoints
backend/tests/test_assistant.py
frontend/src/modules/
  assistant.js             accessible panel, suggestions, transcript and confirmation controls
  assistantActions.js      allowlisted visual dispatcher and live emergency preview refresh
  assistant.css            additive desktop/mobile styling
frontend/verify-stage8-1.mjs
frontend/verify-stage8-1-confirmation.mjs
frontend/verify-stage8-1-mobile.mjs
data/stage8_1-assistant-examples.json
screenshots/stage8.1-*.png
```

Modified integration files: `backend/main.py`, `frontend/src/main.js`, `frontend/src/modules/navigation.js`, `frontend/src/modules/scene.js`, `frontend/src/modules/routeVisualization.js`, and `README.md`. The native normal-navigation controller gained an awaitable `calculate()` entry point so assistant actions reuse its existing route display, directions, arrows, full Route View and floor transformations. Existing emergency endpoint functions are called directly for confirmed persistence, preserving the same storage and broadcast behavior. Route changes request an immediate repaint so the suspended/throttled renderer cannot leave a stale green bitmap after guidance is cleared.

## Intents and tools

Supported intent categories: find room; show floor; normal navigation including accessibility preferences; room information; sensor readings/room sensor summary; floor/building/room occupancy; location/floor/building risk; active incidents; incident location; modeled exit availability; emergency preview; current/unavailable route explanation; prepare assistance; prepare/start/end a persistent evacuation session; capabilities; and unknown/unsupported requests.

The fixed registry exposes `find_room`, `show_floor`, `get_room_information`, `calculate_normal_route`, `get_sensor_readings`, `get_occupancy_summary`, `get_risk_assessment`, `get_active_incidents`, `focus_incident_location`, `get_exit_availability`, `calculate_emergency_route`, `explain_emergency_route`, `prepare_assistance_request`, and `prepare_evacuation_session`. Each has a Pydantic schema with extra fields forbidden and canonical building/location validation. Confirmation-only creation/end handlers are not arbitrary user-selectable tools.

Visual actions are explicitly allowlisted: focus room, select floor, display normal/emergency route, open Hazard View, highlight a reported incident, open room sensor details, populate the assistance form, show exit status, clear guidance and adopt an already-confirmed evacuation session. Action identifiers, profiles, preferences and referenced locations are validated. No returned JavaScript is evaluated, injected as executable content or used to construct arbitrary URLs.

The assistant does not expose shell/Python execution, SQL execution, filesystem access, arbitrary URL retrieval, disaster simulation controls, exit/stair closures, hazard overrides, inspection clearance, incident acknowledgment or incident resolution. Administrator assistant requests are read-only. Existing management UI actions remain available separately and do not become assistant tools. This is not a new authentication boundary over the existing local MVP APIs.

## Natural-language methodology and context

The default is bounded regular-expression/rule-based interpretation, with case/punctuation normalization, room/classroom synonyms, joined forms such as `room203`, ordinal/numeric floor references, explicit `from`/`to` extraction, sensor/category synonyms and normal route/accessibility preferences. Extracted numbers resolve against actual `building.json` IDs. Invalid rooms/floors produce an explicit correction request.

Examples supported include “Take me from Room 101 to Room 306,” “How can I get from 201 to 305?”, “Find room 203,” “Show the second floor,” “Take me to 306 without using stairs,” “Temperature in room 203?”, “Which emergency exits are available?” and “I am in room 306. Help me evacuate.” Missing starting locations are clarified instead of inferred from the last mentioned room.

Conversation state is held in memory under a server-generated, unguessable session identifier. It expires after 30 minutes of inactivity, caps at 256 conversations and retains at most 20 bounded user messages per conversation. The browser keeps its identifier in memory, not shared local storage. New tabs/contexts begin without a conversation ID. There is no endpoint listing other conversations. Clearing removes conversation context without silently ending a persistent evacuation session.

Context distinguishes referenced room, selected floor, requested destination, explicitly selected current location, current route parameters, pending clarification and assistant-started evacuation session. “There” refers to the previously referenced room; it does not establish physical movement. Current location changes only after an explicit statement or user change of the existing current-location selector. Default dropdown values are not silently sent as user location. Every route explanation recalculates against current state rather than presenting old route availability as current.

## Emergency and confirmation behavior

Emergency requests call `EmergencyService.route()` and inherit its elevator exclusion, hard restrictions, unknown-data policy, shaking pause, post-shaking assessment, conflicting-hazard and accessibility limitations. No-route results never fall back to normal shortest-path navigation. Even normal-route assistant requests do not provide route guidance during shaking/assessment, and a normal route intersecting a prohibited edge is withheld with an emergency-mode warning. Risk output is not a structural integrity finding or safety guarantee.

Assistant emergency routes are read-only live previews by default. They do not create sessions. Visual actions retrieve current emergency state again before rendering; restriction/state changes clear preview geometry immediately and refresh it through the same engine. Connection loss clears preview guidance. Persistent sessions are available only through an explicitly prepared and confirmed request and are then adopted by the existing native emergency UI/WebSocket client.

Assistance preparation only populates a form and returns a confirmation requirement. Persistence requires a random action-specific token bound to that conversation, interface and validated parameters. Tokens expire after two minutes and are single-use. Merely saying “yes” without that token cannot commit. A new query supersedes an old confirmation; Cancel discards it. Starting and ending assistant-owned persistent evacuation sessions use the same explicit confirmation gate. The assistant cannot end an arbitrary session by accepting a user-supplied session ID. Student assistance is clearly local simulation only; no responder is contacted.

## Optional Ollama provider

Default operation requires no Internet, paid API, model download or Ollama installation. Optional configuration (before starting the backend):

```powershell
$env:CAMPUSGUARD_ASSISTANT_PROVIDER='ollama'
$env:CAMPUSGUARD_OLLAMA_URL='http://127.0.0.1:11434'
$env:CAMPUSGUARD_OLLAMA_MODEL='your-already-installed-model'
$env:CAMPUSGUARD_OLLAMA_TIMEOUT='1.5'
```

No installation or model pull is performed. Only an explicitly configured loopback HTTP host is accepted; proxies and redirects are disabled. Timeout is bounded to 0.1–3 seconds, generation/output is bounded, and provider errors fall back to deterministic handling. Known deterministic commands do not call the optional model. Unknown queries may request a strictly validated read-only intent classification. The model cannot return tool arguments, actions, executable code, free-form emergency advice or mutation intents. All entities and execution parameters still come from deterministic extraction and schema validation. All response wording and application data come from controlled templates/tools, not an independent safety assessment by the model.

Actual live Ollama integration was **not tested** because no local model/server was installed for this stage. Failure/fallback and output-validation paths were exercised by deterministic tests. The default offline provider was exercised through the running browser and API.

## REST API

- `GET /api/assistant/status`: availability, deterministic method, supported intents/tools/input schemas, optional provider availability and session bounds.
- `POST /api/assistant/message`: `message` (1–1000 characters), optional issued `session_id`, validated `context` (`ui_mode`, optional explicitly selected `current_location_id`) and optional `confirmation_token`.
- `POST /api/assistant/clear`: issued `session_id`; discards only conversation state.

Responses contain `session_id`, `response`, `intent`, `entities`, structured `tool_results`, allowlisted `actions`, optional `clarification`/`confirmation`, `timestamp`, provider information and `simulation_only: true`. Unknown/expired conversation IDs return 404, invalid input/context returns 422 and conversation-capacity exhaustion returns 429. The browser handles errors and guards asynchronous results with a generation counter when clearing a conversation.

Actual wire responses from browser verification are saved in `data/stage8_1-assistant-examples.json`. Conversation identifiers and confirmation tokens are redacted in that artifact; intent, extracted entities, actual tool data, actions and response timestamps remain from the real requests. Examples and executed test/build/browser outcomes are summarized below after verification.

### Actual response excerpts

These are selected fields from real API responses in the saved artifact, not invented conversational examples. Omitted fields include full graph geometry and request-specific timestamps/tokens.

```json
{
  "intent": "find_room",
  "response": "Room 203 · Floor 2 · North Classroom 3.",
  "entities": {"location_id": "room-203"},
  "actions": [{"type":"focus_room","payload":{"location_id":"room-203"}}]
}
```

```json
{
  "intent": "normal_route",
  "response": "Normal indoor route: Room 101 to Room 306, 28.2 m walking, about 55 seconds. This is not emergency guidance.",
  "actions": [{"type":"display_normal_route","payload":{"source":"room-101","destination":"room-306","preference":"shortest"}}],
  "clarification": null,
  "confirmation": null
}
```

The real `explain_route` tool result with both staircases closed contained `status: "unavailable"`, `available: false`, `sourceId: "room-306"` and the existing engine's “No available modeled evacuation route” message. The visual dispatcher rechecked that result and removed green route geometry. The real active-shaking result was `guidance_paused`, with Drop, Cover, and Hold On guidance from the existing engine.

```json
{
  "intent": "assistance",
  "response": "Prepare a LOCAL SIMULATED assistance request at room-306: Step-free evacuation assistance. No responder will be contacted. Confirm to store it.",
  "confirmation": {
    "kind": "assistance",
    "parameters": {"location_id":"room-306","requirement":"Step-free evacuation assistance"}
  }
}
```

Only after the separate explicit confirmation request did the real assistance tool return a unique request ID and status `requested`. The browser checked request counts before preparation, after preparation and after confirmation to establish this behavior.

## Executed validation

All **114 backend tests passed**: the existing 76 plus 38 assistant tests. These cover extraction and synonyms; same-/multi-floor navigation; step-free normal navigation; missing/invalid locations; real and unavailable readings; occupancy coverage; incidents/exits; route permissions and ordinary-elevator exclusion; no-route and shaking behavior; upper-floor step-free limitations; current-state route explanations; follow-ups; context isolation; confirmation expiry/reuse/cross-session protection; persistent session lifecycle; read-only administrator behavior; unsupported mutations/code; strict tool arguments; provider failure/output rejection; bounded input/history and clear; and unavailable application-data handling. Python compilation passed.

The production build passed. Actual emitted sizes (Vite decimal kB):

| Artifact | Raw | Gzip |
|---|---:|---:|
| `index.html` | 0.86 kB | 0.46 kB |
| `index-Cyek9fTD.css` | 53.02 kB | 11.70 kB |
| `controlPages-D-xCdfiC.js` (lazy administrator views) | 22.52 kB | 7.42 kB |
| `index-Bndd3UGo.js` (shared application, Three.js and assistant) | 707.74 kB | 178.18 kB |

Vite's advisory for a main chunk above 500 kB remains. No charting, NLP or LLM client framework was added to the browser bundle.

The main Playwright verification runs 15 scenario groups covering all requested browser behaviors: panel controls; actual room/floor actions; native normal and multi-floor routes; live sensor and follow-up queries; independent browser contexts; real sensor-detected fire and location focus; read-only emergency preview; zero green route geometry for blocked/shaking states; assistance confirmation; persistent session creation/end confirmation; administrator read-only monitoring and a single shared renderer; and mobile layout. Critical console/page errors are captured in `screenshots/stage8.1-browser-results.json`.

Supplementary executed checks:

- `screenshots/stage8.1-confirmation-results.json`: verbal `yes` remains non-persistent, a replacement explicit confirmation button works, and three unsupported/malformed visual actions are rejected.
- `screenshots/stage8.1-mobile-results.json`: the mobile sheet leaves an exposed viewport area and an actual drag rotates the Three.js camera while the assistant is open.

The main scenario also checks camera rotation with the mobile sheet open. Normal directions are hidden while an emergency preview is shown, and read-only previews are labeled as previews rather than given a misleading persistent-session version. The mobile panel adds temporary scroll clearance so the 3D view remains reachable; closing the panel removes that clearance.

All eight requested screenshots are saved:

```text
screenshots/stage8.1-assistant-interface.png
screenshots/stage8.1-natural-language-navigation.png
screenshots/stage8.1-multifloor-route.png
screenshots/stage8.1-sensor-query.png
screenshots/stage8.1-incident-query.png
screenshots/stage8.1-emergency-route.png
screenshots/stage8.1-assistance-confirmation.png
screenshots/stage8.1-mobile-assistant.png
```

Desktop route/sensor/emergency/confirmation and mobile screenshots were visually inspected during implementation. Verification found and corrected a stale rendered-frame issue after route invalidation; the final route/shaking assertions inspect actual green line geometry in addition to text status. Browser emulation and executed interactions are not an exhaustive real-device or assistive-technology audit.

## Startup and verification

Terminal 1:

```powershell
cd F:\CampusGuard-AI\backend
$env:CAMPUSGUARD_SENSOR_DB='F:\CampusGuard-AI\data\stage8_1-local.sqlite3'
$env:CAMPUSGUARD_SENSOR_SEED='42'
python -m uvicorn main:app --host 127.0.0.1 --port 8018
```

Terminal 2:

```powershell
cd F:\CampusGuard-AI\frontend
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8018'
npm run dev -- --host 127.0.0.1 --port 5178 --strictPort --bypass-lock
```

Verification URL: **http://127.0.0.1:5178**. Open the Campus Assistant launcher. The administrator mode uses the same entry point but rejects persistent assistant actions. The bypass-lock flag permits a separate project verification instance without terminating another Vite process.

```powershell
cd F:\CampusGuard-AI\backend
python -m unittest discover -s tests -v
python -m compileall -q assistant main.py dashboard.py navigation sensors detection emergency tests
cd ..\frontend
npm run build
node verify-stage8-1.mjs
node verify-stage8-1-confirmation.mjs
node verify-stage8-1-mobile.mjs
```

The browser script uses project-local Playwright and installed Chrome, calls actual simulation APIs and saves real screenshots. Use an isolated database for verification. Older verification telemetry processes launched for Stages 6/7 were stopped by their own known tool sessions to avoid competing simulation loops; unrelated processes were not terminated.

## Limitations

The deterministic parser supports a bounded set of English sentence patterns, not unrestricted language understanding. Ambiguous/unsupported requests receive clarification or capability suggestions. Some aliases, complex multi-intent sentences, multilingual queries and arbitrary building locations are outside this stage. Referenced locations are not indoor positioning. Route previews are recalculated snapshots with communication limitations, not certified evacuation instructions. Upper-floor step-free limits and local-only assistance remain unchanged.

Conversation state and confirmations are process-local; restarting the backend expires them. Persistent evacuation/assistance state remains in the existing SQLite subsystem. This local MVP has no production authentication/authorization; opaque assistant session identifiers isolate conversational context but do not secure all pre-existing management APIs. No actual emergency service contact, certified safety guarantee, structural integrity assessment or real-world detector accuracy is claimed. Large incident responses are summarized to keep replies bounded; complete structured tool results retain the available application records.
