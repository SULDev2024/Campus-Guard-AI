# Stage 8.3 implementation report

## 1. Initial audit

The actual Stage 8.2 production application was opened in Chrome. The student view, eight original administrator pages and all seven requested viewport sizes were exercised and captured before changes. Scrolled administrator detail screenshots are also saved. Findings: very small secondary/control text; duplicate Stage 4 styles; large map/metrics context pushing every administrator task below the first screen; overlapping exit/architectural labels; a missing compact original shield identity; expensive recurring shadows; per-frame vertical route buffer allocation; repeated sensor-wide work per reading; and eager assistant code. The existing scientific limitations and all 13 assistant task failures were reviewed, not tuned away. Baseline responsive checks found no document-wide horizontal overflow; the refinement improves hierarchy/interaction rather than claiming to fix an observed overflow that did not exist.

## 2. Design system and branding

A centralized refinement.css token layer defines light surfaces, #0f172a ink, readable muted text, blue actions, teal identity, eight-pixel spacing rhythm, rounded controls/cards, restrained shadows and text-labeled status colors. System fonts keep operation offline. An original shield/wayfinding SVG is used for the mark and favicon; navigation uses a shared small SVG icon system. Header, page titles, browser tab title and simulation language are consistent. Legacy layout foundations are reused; no React or additional UI framework was introduced.

## 3. Student interface

Room search, manually selected start/destination, accessibility preferences and primary route actions remain together. Textual route summaries keep distance/time, floors, preference, status and step instructions. The twin has explicit fit-building/fit-selected-room/fit-route/reset controls and a compact explanatory map key. On mobile, navigation controls use a dismissible nonmodal bottom sheet; opening the assistant closes it so two sheets do not stack. The map remains interactive above the assistant. Live updates do not repeatedly reset the camera.

## 4. Administrator interface

Six primary live metrics emphasize sensors, incidents, critical risk, evacuation and assistance; remaining metrics remain available in a labeled disclosure. Task pages show their actual tables/filters immediately. Digital-twin context is explicitly available on demand and automatically revealed for location/selected-route actions. Overview retains the map, floor summaries, exits and inspection. Sensor, incident, evacuation, assistance, analytics, timeline and Simulation Lab pages are retained. Scientific Evaluation additionally has a dedicated navigation entry while remaining available from Analytics. Data is still loaded from the existing services.

## 5. Architectural digital twin and camera

The same authoritative building.json and graph coordinates are unchanged. Static architectural geometry is batched per floor/material, with selectable room meshes preserved. Matte walls, subtle floor/corridor colors, real modeled door leaves and stair details remain compatible with the existing geometry; no decorative doors/exits or physical fire effects were added. Stairs A/B, elevator, floor and exit labels are clearer. Overlapping architectural labels yield to current-route and hazard labels. Fit-building uses projected bounding-box corners and actual viewport aspect. Automatic route fit includes both current and target floor offsets. Manual orbit, pan and zoom cancel a pending fit transition.

## 6. Navigation and emergency visualization

Actual graph segment coordinates, six-pixel green paths, ten-pixel white outlines, direction arrows, start/destination pins and transition labels remain. Unrelated floors retain the 12% context treatment. Route buffers update with actual floor displacement and container resizing. Repeated restriction labels are consolidated by canonical location/floor; policy edges are unchanged. Unknown, warning, high, critical, unavailable and modeled available states retain text, not color alone. Invalidated/unavailable/shaking guidance clears real green geometry; no normal-route fallback is added. Unavailable and assistance-required states are named explicitly even when a route-update message only describes recalculation. A discovered normal-navigation race is fixed with AbortController and generation guards: clearing a pending request cannot later resurrect its route.

## 7. Sensors, live state and assistant

Shared compact marker geometry uses distinct shapes for the five sensor types, a visible type filter, selection emphasis, offline wireframes and stale styling. A selected-marker card reads actual values/status/timestamp, with unavailable readings distinct from zero. Existing WebSocket clients and store are reused; page switching does not create page-specific sockets. The assistant code/style load on demand, with bounded load/fetch failures and retry controls. Conversation isolation, allowlisted actual tool dispatch and explicit persistence confirmations remain unchanged; no model or internet dependency is added.

## 8. Research presentation

Saved Stage 8.2 results load read-only. Metric cards explicitly separate routing-policy violations, synthetic anomaly F1, offline intent recognition and system latency. Temporal incident counts have their own table. Category jump links, paired chart grids, configuration disclosures and native keyboard-operated enlarged-chart dialogs improve inspection. All failure IDs and limitations remain visible. No experimental values, PNG/SVG scientific artifacts, expected outcomes or methodology were changed.

## 9. Accessibility and states

Visible focus, skip-to-map, labeled SVG buttons, named compact navigation, keyboard room/floor/fit alternatives to the canvas, textual directions, meaningful connection/hazard announcements, larger mobile inputs/targets, native chart-dialog focus/escape behavior and reduced-motion camera/floor handling are included. Page, assistant, data and bootstrap requests have bounded loading/error handling; missing research results have a clear empty state. Data-quality labels retain unknown/unavailable semantics. This is not a formal accessibility certification or an exhaustive screen-reader/real-device audit.

## 10. Responsive and browser verification

The final regression script completed 14 groups with 0 captured errors. It records student and administrator checks at 1920x1080, 1440x900, 1366x768, 1024x768, 768x1024, 390x844 and 360x800 in data/stage8_3/browser-results.json. The reused Stage 8.1 flow completed 15 groups with 0 errors.

- Production boot, original branding, single WebGL renderer and connected student interface
- Room search, actual raycast room selection, floor filtering and fit-selected-room
- Actual mouse orbit, right-drag pan and wheel zoom preserve manual interaction
- Thick real multi-floor route, white outline/arrows, unrelated-floor transparency and changing-floor geometry alignment
- Delayed normal-navigation response cannot restore a cleared route
- Sensor view and shared marker type filtering are accessible
- On-demand offline assistant loads and executes actual tools
- All nine administrator pages load; live readings, preserved failures and keyboard-operated enlarged research charts
- Page switching reuses the three application WebSocket clients
- Sensor-based fire, actual versioned rerouting and no-route clearing remain intact
- Both interfaces avoid horizontal overflow at all seven viewport sizes; mobile navigation sheet calculates an actual route
- Actual WebSocket reconnection resynchronizes; simulation reset preserves research results
- Evaluation empty state handles missing saved artifacts
- Touch tap, actual emulated touch orbit and reduced-motion boot work

Additional reused checks:

```json
{
  "stage8.3-session-isolation-results.json": {
    "passed": true,
    "errors": []
  },
  "stage8.3-confirmation-results.json": {
    "passed": true,
    "errors": []
  },
  "recovery-results.json": {
    "checks": [
      "Backend unavailable state and explicit reload/recovery work",
      "Map type filter remains synchronized when selecting a sensor",
      "Saved-results error retry and native chart-dialog focus restoration work",
      "Assistant chunk failure presents retry and recovers"
    ],
    "errors": []
  },
  "final-state-results.json": {
    "checks": [
      "Unavailable route is explicitly named in the panel and has zero green guidance",
      "Upper-floor step-free request explicitly requires assistance and invents no route",
      "Native assistance action stores a real local request and administrator table loads actual records",
      "Overview screenshot shows actual fresh telemetry rather than an unfinished table load"
    ],
    "errors": []
  }
}
```

## 11. Performance methodology and measured results

Before measurements were captured from the existing Stage 8.2 production build, archived in data/stage8_3/before-dist, before interface changes. After measurements use the latest production build. Both use the same installed Chrome channel, headless mode, SwiftShader, 1440 x 900 viewport, default device scale, the same local FastAPI instance, production preview server and five scenario operations. The isolated server uses seed 701 and data/stage8_3-review.sqlite3. No demonstration database is used for these checks.

Three navigations record DOMContentLoaded, browser load event and wall time from navigation dispatch until the real Three.js renderer frame counter exceeds one. The bootstrap now dynamically imports the application, so DOM/load events can precede 3D initialization; they are retained in raw data but are not treated as evidence that the building became usable sooner. The wall-to-building measure includes browser automation/polling and initialization. First navigation and subsequent cached navigations are all retained.

Following a 500 ms warm-up, each rendering condition has three requested two-second windows. The actual elapsed monotonic browser time is the denominator; automation or rendering delays can make windows longer. Frame counts use renderer.info.render.frame, not requestAnimationFrame callbacks. Conditions: normal building, real mouse camera drag, exploded-floor toggles every 450 ms, an actual room-101 to room-306 route, and a real emergency-session staircase closure with replacement guidance. Shadows, renderer cap and materials are the delivered settings, not a measurement-only quality switch. Rendering remains capped at 30 Hz, pauses when hidden, and is measured with software graphics. Scenario order and viewport are identical, while the backend's normal telemetry, CPU scheduling, caches and thermal state evolve.

Total JavaScript is the sum of every emitted .js file. Initial JavaScript is the sum of actual .js response bodies requested during initial student boot, before administrator pages or the assistant are opened. Largest chunk is an emitted file size, not a download reduction. Gzip figures use the same Node zlib default compression in both runs; they are estimates of compressed payloads, not network transfer/header measurements, and can differ from Vite's displayed gzip estimates. No Vite warning threshold was increased. Main CSS/assistant CSS sizes and exact file names are recorded in the build log.

Heap bytes from performance.memory are retained as optional raw Chromium diagnostics only. They are shared/approximate and not sufficient to claim a memory reduction or prove absence of leaks. There is no production load, field-device, battery, assistive-technology certification or real-world safety validation. These descriptive samples do not support statistical-significance or population confidence claims.

| Metric | Before (bytes) | After (bytes) | Change (bytes) |
|---|---|---|---|
| total_js | 735432 | 764318 | 28886 |
| largest_js | 707799 | 595858 | -111941 |
| initial_js | 707799 | 722813 | 15014 |
| total_gzip | 186886 | 197055 | 10169 |
| initial_gzip | 177032 | 182080 | 5048 |

| Condition | Phase | n | Mean | Median | Sample SD | P95 | Min | Max |
|---|---|---|---|---|---|---|---|---|
| normal | before | 3 | 4.402 | 4.443 | 0.083 | 4.456 | 4.307 | 4.458 |
| normal | after | 3 | 9.586 | 9.447 | 0.314 | 9.896 | 9.365 | 9.946 |
| orbit | before | 3 | 4.26 | 4.166 | 0.494 | 4.731 | 3.82 | 4.794 |
| orbit | after | 3 | 8.018 | 8.058 | 0.074 | 8.063 | 7.933 | 8.063 |
| exploded | before | 3 | 3.765 | 3.751 | 0.096 | 3.855 | 3.677 | 3.867 |
| exploded | after | 3 | 7.733 | 7.824 | 0.26 | 7.925 | 7.44 | 7.937 |
| multi_floor | before | 3 | 2.926 | 2.919 | 0.026 | 2.952 | 2.904 | 2.955 |
| multi_floor | after | 3 | 7.426 | 7.43 | 1.474 | 8.751 | 5.95 | 8.898 |
| hazard | before | 3 | 2.786 | 2.94 | 0.3 | 2.974 | 2.44 | 2.978 |
| hazard | after | 3 | 6.285 | 5.958 | 0.569 | 6.844 | 5.953 | 6.942 |

The larger application bytes are a measured tradeoff. The new shared rendering-engine chunk is still required initially and still triggers the >500 kB advisory. No advisory threshold was raised. See PERFORMANCE_OPTIMIZATION_REPORT.md for load statistics, raw sample paths and limitations.

## 12. Files created or modified

Created frontend/src/bootstrap.js; modules/refinement.css, refinements.js, icons.js and assistantLoader.js; browser/measurement/reproduction scripts and data/stage8_3 artifacts. Modified existing scene, building, controls, routeVisualization, sensorVisualization, sensors, interaction, navigation, controlShell, controlPages, evaluationResults, assistant, ui and main modules; favicon.svg; index.html; vite.config.js; base style.css (exact duplicate removal); README.md. No backend application functionality or scientific evaluation implementation was changed. No building JSON, room/floor IDs, sensor positions or navigation graph definitions changed.

## 13. Tests and build

All existing **133 backend tests passed**; Python compilation passed (data/stage8_3/backend-tests.log and compile.log). The isolated 111-case assistant evaluation smoke run retained intent 100/111, exact tasks 98/111, session isolation and confirmation/replay compliance; outputs are separate under data/stage8_3/evaluation-smoke. Production build passed; exact sizes/advisory are saved in frontend-build.log. Browser automation uses the existing local Playwright + installed Chrome setup. An exploratory regression selector incorrectly expected an h2 inside Simulation Lab; it was corrected to wait for its actual native controls. The room-selection test now waits for an automatic camera fit to finish before clicking a projected coordinate, and the touch selector names the actual floor button rather than hidden incident actions. The multi-session test permits cleared guidance while waiting for the current selected session and records any incorrectly displayed source. Screenshot review additionally found and corrected a shared screen-reader-only style that had depended on the lazy assistant stylesheet, mobile administrator-navigation leakage, and the launcher overlapping the mobile navigation sheet. Final browser outcomes are the saved JSON, not exploratory failure screenshots.

## 14. Screenshots

- `screenshots/stage8.3-student-desktop.png`
- `screenshots/stage8.3-student-mobile.png`
- `screenshots/stage8.3-control-center.png`
- `screenshots/stage8.3-digital-twin.png`
- `screenshots/stage8.3-multifloor-navigation.png`
- `screenshots/stage8.3-sensor-monitoring.png`
- `screenshots/stage8.3-fire-detection.png`
- `screenshots/stage8.3-emergency-evacuation.png`
- `screenshots/stage8.3-dynamic-rerouting.png`
- `screenshots/stage8.3-no-route.png`
- `screenshots/stage8.3-assistance-center.png`
- `screenshots/stage8.3-campus-assistant.png`
- `screenshots/stage8.3-scientific-evaluation.png`
- `screenshots/stage8.3-simulation-lab.png`

Before screenshots use stage8.3-before-*; complete page details use stage8.3-before-detail-*. After comparison screenshots use stage8.3-after-*. All fourteen final views were visually inspected; mobile/desktop screenshot findings were corrected and reverified. Final screenshots are actual application captures.

## 15. Preservation and limitations

72 saved scientific artifacts were hashed before refinement; mismatches after verification: 0. The frozen assistant dataset/parser and backend emergency/detection logic remain intact. Stage 8.2 frontend source hashes are intentionally historical; new Stage 8.3 hashes are saved separately.

Three repeated rendering windows per condition and three navigations; descriptive single-machine results.

Backend normal scenario reset; telemetry state evolves, and background CPU/thermal/cache conditions are not fully controlled.

Software graphics do not predict hardware GPU frame rate.

Delivered model framing, materials and shadow resolution changed; these are matched task-level application measurements, not an isolated shader microbenchmark.

performance.memory is Chromium-specific approximate heap telemetry; no cross-run memory reduction or leak claim.

Additional limits: sensor updates are simulated; locations are manually selected; assistance has no responder connection; no field-safety/structural claims are made. The deterministic assistant still has the recorded paraphrase failures. Headless software rendering remains relatively slow despite measured improvement. Browser touch/trackpad-like wheel/drag emulation does not replace physical device testing. No Stage 8.4 or unrelated feature work was undertaken.

## 16. Exact startup and verification

```powershell
# API, isolated review database
cd F:\CampusGuard-AI\backend
$env:CAMPUSGUARD_SENSOR_DB='F:\CampusGuard-AI\data\stage8_3-review.sqlite3'
$env:CAMPUSGUARD_SENSOR_SEED='701'
python -m uvicorn main:app --host 127.0.0.1 --port 8020
# Production frontend preview, second terminal
cd F:\CampusGuard-AI\frontend
npm run build
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8020'
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5180 --strictPort
# Browser verification (simulation APIs mutate only this isolated database)
node verify-stage8-3.mjs
node verify-stage8-3-flows.mjs
node verify-stage8-3-isolation.mjs
node verify-stage8-3-confirmation.mjs
node measure-stage8-3.mjs after
# Backend regression
cd ..\backend
python -m unittest discover -s tests -v
python -m compileall -q evaluation assistant detection emergency navigation sensors main.py dashboard.py tests
```

Verification URL: **http://127.0.0.1:5180**. No unrelated process was terminated; only isolated project instances were used. Work stops at Stage 8.3.
