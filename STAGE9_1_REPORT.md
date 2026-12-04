> Publication note: historical measurements below are unchanged. Older local-only evidence paths are shown as code; use the [restored screenshot gallery](docs/SCREENSHOTS.md) for public application captures. Original report copies are retained in the local publication backup.

# Stage 9.1 — Advanced indoor navigation and intelligent labels

Combined implementation report for Sections 1–43. Verified on 3 December 2026. Stage 9.1 extends the existing Vite/Three.js application and shared navigation renderer. The physical building JSON, route graph, backend policies and saved experiments were not changed.

## Original problems and checkpoint — Sections 1–2, 26

The original source and Stage 8.3/8.4 reports were inspected. The original application was captured before edits at 1440×900, including Room 306 → Room 101 using stairs. Full-height walls concealed horizontal walking segments; the intermediate landing was hard to distinguish; transition labels competed with stairs; three-line endpoint cards obscured the model. The old collision pass protected large cards and only hid some architectural labels. Ordinary room labels had no shared focus/touch detail system or camera-distance policy.

The source checkpoint is `data/stage9_1/checkpoint/src`. SHA-256 manifests were recorded before edits and checked afterward. The existing tracked demo was restarted for final regression isolation, retaining the previous database and creating a fresh GUID database. Only project-owned processes with matching PID/creation time were stopped by the existing scripts.

## Advanced Route View and physical geometry — Sections 3–8, 15, 20

`routeVisualization.js` remains the sole route renderer and owns the currently displayed route and appearance state. Normal navigation, assistant actions, emergency previews, persisted emergency sessions and administrator selected routes reuse it. No additional WebGL context or competing route implementation was introduced.

Multi-floor routes automatically activate Advanced Route View, separate floors, apply a low-wall cutaway and fit the journey. All actual involved floors, including intermediate landings, come from backend nodes/segments. Same-floor routes keep physical floor elevations and fade unrelated architectural floors to 12%. Intermediate route floors retain 76% architectural opacity. Critical warning context is preserved even when a different floor is inspected.

Spacing is a visual offset in `floorTargets`, interpolated by the existing floor controller. Compact adds 2.8 m between adjacent levels, Comfortable 4.6 m and Expanded 7 m. The automatic default derives from wall height plus clearance, with Expanded on narrow viewports. An explicit user spacing choice is respected. These offsets never enter backend distance, time or graph calculations.

Every floor's walls, doors, rooms, labels, sensors, hazard objects, horizontal routes and endpoint pins remain children of the same floor group. Vertical connectors interpolate actual route coordinates between current floor offsets. Main and selected transition buffers update during spacing animation; original staircase switchbacks/landings are retained without invented corridor walks.

Architecture batches now retain a wall role. Low-wall mode scales only wall display meshes to 22% height and restores their original transforms later. Transparent mode uses 22% of the wall material's floor-adjusted opacity. Normal and Automatic modes are available. Doors, floor plates, room boundaries and circulation cores retain their locations. Existing per-floor material clones prevent opacity changes leaking into other floors or non-wall objects. Clearing navigation and Normal Building restore normal-height walls; source geometry remains immutable.

Walking lines retain six-pixel green Line2 strokes, ten-pixel white outlines and white directional arrows. Vertical movement uses blue strokes and actual directional arrows. Route line materials participate in the transparent render pass with explicit ordering, keeping guidance visible above faded architecture. Compact transition text includes the actual core and departure/arrival levels; complete names are in focused/selected details and backend instructions.

## Camera and interactive instructions — Sections 10–14

Full-route fitting projects bounds of the involved floor plates, current and target offsets, and marker clearance into the actual viewport aspect ratio. The camera uses a clear elevated view; its supported distance/far plane expands when required for a narrow viewport. Small step fits respect OrbitControls' minimum distance, preventing an endless tween. Step bounds also include target floor offsets, so selecting a step while floors are collapsed keeps its endpoints framed throughout the resulting separation. Manual orbit, zoom or pan cancels a fit. Telemetry does not initiate camera fits. Container resizing refits the full route or current step as appropriate. Reduced-motion preferences snap camera/floor changes.

The existing panel retains backend start/destination, physical distance, estimated time, floors, preference and ordered instructions. Clicking an instruction highlights its real segment and relevant circulation core and fits that segment. Previous/Next and Fit Full Route remain available. The journey overview is generated by consecutive floor visits in actual node order, so a later revisit is not deduplicated away. Intermediate entries distinguish actual walking from a landing. Overview buttons inspect their floor and synchronize scene/view controls. Emergency instructions are also selectable.

The existing floor buttons and compact Route view settings provide Full Route, Current Step, Single Floor and Normal Building. The existing Clear control removes active guidance. No indoor tracking is claimed: selecting a step represents manual progress.

## Intelligent label architecture — Sections 9, 27–39

The focused new `smartLabels.js` controller manages the existing CSS2D elements. Metadata identifies type, actual floor/location, priority, short text and safe detailed text. It reuses label DOM, maintains one delegated interaction system and creates one reusable tooltip. Dynamic label content uses `textContent`; no label information is interpreted as HTML.

Permanent three-line endpoint cards were replaced with small blue/green pins and short room numbers or modeled exit identifiers. Ordinary rooms, circulation features, restrooms, exits and sensor labels share compact backgrounds, small corners and no heavy borders/shadows. Full start/destination information remains in the navigation panel. Modeled exit openings remain visible; duplicate architectural/status exit labels are suppressed.

| Type | Screen text size | Default opacity |
|---|---:|---:|
| Room | 10 px | 66% |
| Stair/elevator/restroom | 11 px | 76% |
| Modeled exit | 11 px | 80% |
| Sensor | 10 px | 60% |
| Floor | 13 px | 94% |
| Start/destination | 12 px | 96% |
| Required transition | 11 px | 96% |
| Critical warning / blocked exit | 11 px | 100% |

Hovered, focused or pinned labels become fully opaque and slightly enlarge where applicable. Room hover temporarily highlights its actual room mesh; closing the detail restores appearance. Selecting a room label also updates the existing room panel. Selection/focus uses safe actual names and floor data. Sensor detail reads the current sensor object rather than an invented value. Selected/emergency opacity cannot be reduced by the ordinary slider. Ordinary opacity is clamped to a readable 50% minimum. Unrelated floor identification fades; Smart/Minimal suppress unnecessary unrelated floor labels for a same-floor route.

Smart Labels is the default. It filters low-priority room/sensor details by camera distance, viewport width, involved floors and selected step. Minimal retains essential route, floor, exit, critical and selected-location information. All permits ordinary architectural labels while keeping collision handling and compact sizes. Mode and ordinary opacity persist locally. Floor group transforms keep every label attached during separation.

Critical warnings, blocked exits, endpoints and required transitions outrank floor/exit/circulation information, which outranks ordinary rooms and unselected sensors. Selected labels receive priority. Labels reserve route-arrow and endpoint pixels. Visible candidates are processed in priority order with a bounded set of nearby vertical offsets and short leader lines. Low-priority collisions are hidden. Required labels try additional positions and remain available if the view is exceptionally crowded. A second local pass prevents required transition labels from overlapping each other when arrow reservations fill the column. Offsets are retained between updates to reduce flicker. Floor identification is anchored at an outer physical floor corner; its vertical offset is limited to 8 pixels. Short horizontal offsets and leader lines resolve nearby exit/route conflicts, and a medium-priority floor label yields if no bounded position is available. It never jumps across another floor.

One compact tooltip is positioned above or below its marker and clamped within the map viewport. It does not intercept camera input. Hover exit, Escape, outside tap, camera manipulation, route/step changes or obsolete labels dismiss it. Keyboard focus reveals the same information; Enter/Space selects. Touch labels have larger invisible targets; a tap selects, while a drag or multi-touch gesture does not select a room. OrbitControls and label events share the viewport surface, so starting a gesture on a label still rotates/pans the building. Existing mobile instruction/assistant sheets remain intact.

The authoritative model has two open-perimeter emergency exits and staircase/elevator/restroom entrances; it does not define a separate public entrance with accessibility/availability metadata. No new entrance or accessibility claim was invented. The entrance/exit screenshot shows the modeled openings and circulation approaches. Exit details state actual modeled availability and restrictions; architectural-only details explicitly identify missing information.

## Emergency, assistant and mobile compatibility — Sections 16–18, 30–32, 36, 38

Backend evacuation policy, shaking/post-shaking restrictions, closures, accessibility outcomes, confirmation gates and rerouting were preserved. Invalidated/unavailable guidance clears immediately; replacement geometry comes only from the existing accepted backend route. There is no normal-route fallback for an ineligible emergency route. A blocked exit on an otherwise hidden floor causes faint architectural context to be retained while its critical label stays fully opaque. Changes to hazard labels also refresh critical floor visibility. Hazard labels remain independent of ordinary label opacity/modes.

The assistant's shared renderer activates the same advanced view. Both explicit room-pair requests were exercised. “Take me to Room 306 without using stairs” correctly requests a starting room when none is established; the explicit step-free form exercises the real elevator route. Assistance/session persistence still requires the existing explicit confirmation buttons. There is no GPS or automatic user-position inference.

Mobile checks use 390×844 emulation, invisible label targets, viewport-bounded details, outside dismissal, touch orbit and reduced motion. The existing regression suite additionally covers seven viewport sizes for both student and administrator layouts. This is browser emulation, not a physical-device certification.

## Performance and resource management — Sections 19, 39

Label discovery/layout runs only after relevant scene/camera/viewport/route/preference changes and is throttled to at most 10 Hz. It does not rebuild all labels on animation frames. Collision calculations skip invisible candidates and reserve at most 250 route marker/arrow anchors. Existing 30 FPS renderer cap, pixel-ratio cap, batched geometry, shared sensor shapes, material caches, shadow scheduling and offscreen suspension are retained. Replaced route/transition/marker objects are disposed. Delegated listeners, observers and resize timers have cleanup paths. Repeated route checks compare label count and geometry allocation.

Actual measurements use the same script, Chrome 158.0.8127.89, SwiftShader software rendering, 1440×900, Room 306 → Room 101 with stairs, three two-second samples after the same initial delay. They are local observations, not a hardware-GPU benchmark or statistical guarantee.

| Phase | Mean rendered FPS | Individual samples |
|---|---:|---|
| Before | 6.26 | 5.41, 6.92, 6.44 |
| After | 15.98 | 15.84, 16.37, 15.73 |

The final measurements explicitly reset simulated hazards/overrides and record authorized post-shaking clearance before sampling; the active route and walking-line count are saved. The baseline used the already-running demo. Database age, background machine load and run order were not controlled, so this is not an isolated causal estimate of the label controller’s speed.

Raw results: before (local historical evidence: `data/stage9_1/before-performance.json`), after (local historical evidence: `data/stage9_1/after-performance.json`). Geometry/draw/heap samples are included in those files. JavaScript heap varies with garbage collection; no leak claim is based on a single heap sample. The repeat-navigation test checks stable label/geometry counts directly. The production build retains the existing >500 kB shared Three.js chunk warning.

## Verification and corrections — Sections 21–22, 40

Backend: **133 tests passed** (`data/stage9_1/backend-tests.log`). Python compilation and JavaScript syntax results are saved separately. Production build output is in `data/stage9_1/frontend-build.log`; the tracked startup also builds the same source.

The Stage 9.1 browser checks exercise all six requested room pairs, explicit step-free elevator routing, spacing changes and connector alignment during animation, wall modes, selected instructions, journey modes, clearing, repeated route calculations, upper-floor emergency routing, a real staircase closure/reroute, no-route clearing, the three assistant prompts, mobile selection/dismissal and persisted label preferences. Supplementary checks inspect actual transition label rectangles, zoom-dependent room density, sensor keyboard details, full-opacity blocked exits in every mode, small-step camera settling and reduced-motion touch orbit. A final fresh mobile run additionally checks the automatic Expanded spacing default, all three physical floor labels in the correct order without overlaps against visible route/exit/transition labels, and touch details (`floor-placement-results.json`). A focused camera regression projects actual backend transition endpoints after selecting a step from collapsed Expanded floors and checks both endpoints remain inside the viewport (`step-camera-results.json`).

The existing Stage 8.4 frontend scripts cover normal/emergency flows, simulated fire, shaking restrictions, assistant confirmations, student/administrator session isolation, retry/recovery, all administrator pages, manual mouse controls and seven responsive viewport sizes. Raw final exit statuses:

| Script | Exit code (0 = pass) |
|---|---:|
| `verify-stage8-4-flows.mjs` | 0 |
| `verify-stage9-1-supplement.mjs` | 0 |
| `verify-stage9-1.mjs` | 0 |
| `verify-stage8-4.mjs` | 0 |
| `verify-stage8-4-confirmation.mjs` | 0 |
| `verify-stage8-4-isolation.mjs` | 0 |
| `verify-stage8-4-recovery.mjs` | 0 |
| `measure-stage9-1.mjs` | 0 |
| `record-stage9-1.mjs` | 0 |
| `verify-stage9-1-floor-placement.mjs` | 0 |
| `verify-stage9-1-step-camera.mjs` | 0 |

Detailed evidence is in `data/stage9_1/*-final.log`, `browser-results.json`, `supplement-results.json` and `final-test-statuses.json`. An application/API success alone was not treated as visual verification. Actual screenshots were opened and inspected for the before/after route, wall modes, elevator/same-floor paths, compact markers, hover details, emergency warnings, label modes and mobile selection.

Initial failures are retained rather than hidden. Visual inspection exposed overlapping transition-label fallbacks; a second placement pass corrected them. The old frontend suite exposed touch orbit blocked by label hit targets. Moving OrbitControls to the common viewport then exposed canvas room-selection events being lost to pointer capture; room/sensor interaction now shares that surface, with explicit label selection and drag/multi-touch guards. A supplemental test also revealed a blocked exit hidden by Single Floor mode, now retained as critical context. Another supplemental failure was an ambiguous test selector, corrected to the actual floor-button class. The assistant flow initially failed its zero-active-session precondition after accumulated development runs; final isolation uses a fresh retained-history demo database rather than changing application policies or weakening that assertion. A final mobile visual pass also exposed floor-identification offsets crossing levels; outer-corner anchors with constrained vertical movement corrected this. A hover test was corrected to move away before re-entering after Escape, since stationary hover should not reopen dismissed details. Recording initially encountered retained post-shaking assessment state; explicit documented test preparation now obtains simulated clearance rather than changing any application policy. Earlier logs/results remain in the evidence directory.

## Required screenshots and recording — Sections 23, 40–41

All 23 required PNG paths are listed below. Missing files at report generation: **0**. Before/after pairs use the same 1440×900 viewport and matching room-pair/preference where practical. Automatic camera positioning changes the after viewing angle intentionally. Images are actual application captures; no synthetic app screenshots were used.

- stage9.1-before-route-306-101.png (local historical evidence: `screenshots/stage9.1-before-route-306-101.png`)
- stage9.1-after-route-306-101.png (local historical evidence: `screenshots/stage9.1-after-route-306-101.png`)
- stage9.1-route-101-306.png (local historical evidence: `screenshots/stage9.1-route-101-306.png`)
- stage9.1-intermediate-floor.png (local historical evidence: `screenshots/stage9.1-intermediate-floor.png`)
- stage9.1-transparent-walls.png (local historical evidence: `screenshots/stage9.1-transparent-walls.png`)
- stage9.1-low-wall-cutaway.png (local historical evidence: `screenshots/stage9.1-low-wall-cutaway.png`)
- stage9.1-expanded-floor-spacing.png (local historical evidence: `screenshots/stage9.1-expanded-floor-spacing.png`)
- stage9.1-step-by-step-navigation.png (local historical evidence: `screenshots/stage9.1-step-by-step-navigation.png`)
- stage9.1-elevator-route.png (local historical evidence: `screenshots/stage9.1-elevator-route.png`)
- stage9.1-same-floor-route.png (local historical evidence: `screenshots/stage9.1-same-floor-route.png`)
- stage9.1-emergency-route.png (local historical evidence: `screenshots/stage9.1-emergency-route.png`)
- stage9.1-emergency-rerouting.png (local historical evidence: `screenshots/stage9.1-emergency-rerouting.png`)
- stage9.1-mobile-navigation.png (local historical evidence: `screenshots/stage9.1-mobile-navigation.png`)
- stage9.1-labels-before.png (local historical evidence: `screenshots/stage9.1-labels-before.png`)
- stage9.1-labels-after.png (local historical evidence: `screenshots/stage9.1-labels-after.png`)
- stage9.1-compact-start-destination.png (local historical evidence: `screenshots/stage9.1-compact-start-destination.png`)
- stage9.1-entrance-exit-markers.png (local historical evidence: `screenshots/stage9.1-entrance-exit-markers.png`)
- stage9.1-room-label-hover.png (local historical evidence: `screenshots/stage9.1-room-label-hover.png`)
- stage9.1-exit-label-hover.png (local historical evidence: `screenshots/stage9.1-exit-label-hover.png`)
- stage9.1-smart-labels.png (local historical evidence: `screenshots/stage9.1-smart-labels.png`)
- stage9.1-minimal-labels.png (local historical evidence: `screenshots/stage9.1-minimal-labels.png`)
- stage9.1-expanded-floors-labels.png (local historical evidence: `screenshots/stage9.1-expanded-floors-labels.png`)
- stage9.1-mobile-label-selection.png (local historical evidence: `screenshots/stage9.1-mobile-label-selection.png`)

A short actual browser recording is saved as `data/stage9_1/stage9.1-navigation-demo.webm`. Longer development recordings, when retained, are in `data/stage9_1/video`.

Before/after route comparison:

Before: Room 306 to 101 (local historical evidence: `screenshots/stage9.1-before-route-306-101.png`)

After: Room 306 to 101 (local historical evidence: `screenshots/stage9.1-after-route-306-101.png`)

## Preservation — Sections 1, 22, 25, 43

The SHA-256 check covers the original submission ZIP and all **72** files under `evaluation_results`: **73 files, zero changes**. See integrity results (local historical evidence: `data/stage9_1/preservation-results.json`) and both manifests. The submission ZIP remains:

`EC940F99B74DB92E53D949AD6B63BD23A367D1C7D5041BF5C3D1A509C646BD00`

Saved scientific metrics, known failures and source-hash artifacts remain historical evidence. They were not regenerated or edited to match the new UI. Original V1.0 release/startup/submission instructions remain in README and the unchanged submission archive.

## Changed and added files — Sections 20, 24, 42

Changed/new application source compared with the checkpoint:

- `frontend/src/main.js`
- `frontend/src/modules/building.js`
- `frontend/src/modules/controls.js`
- `frontend/src/modules/hazardVisualization.js`
- `frontend/src/modules/interaction.js`
- `frontend/src/modules/navigation.js`
- `frontend/src/modules/refinement.css`
- `frontend/src/modules/refinements.js`
- `frontend/src/modules/routeVisualization.js`
- `frontend/src/modules/scene.js`
- `frontend/src/modules/sensorVisualization.js`
- `frontend/src/modules/smartLabels.js`

Validation/recording scripts: `frontend/verify-stage9-1.mjs`, `frontend/verify-stage9-1-supplement.mjs`, `frontend/verify-stage9-1-floor-placement.mjs`, `frontend/verify-stage9-1-step-camera.mjs`, `frontend/measure-stage9-1.mjs`, `frontend/record-stage9-1.mjs`, `frontend/inspect-stage9-1.mjs` and `frontend/smoke-stage9-1.mjs`.

Also created this report, updated README with the Stage 9.1 entry, rebuilt existing production assets under `frontend/dist`, and saved actual screenshots/recordings plus checkpoint/raw evidence under `data/stage9_1`. No backend policy or physical building data was changed.

## Combined requirement coverage — Sections 1–43

| Sections | Implementation / evidence |
|---|---|
| 1–2 | Source/report audit, original captures, checkpoint and immutable artifact manifests |
| 3–5 | Automatic advanced view, adjustable visual floor offsets, four architectural wall modes |
| 6–8 | Green/white walking lines, blue real vertical paths, actual floor/landing order |
| 9–10 | Compact endpoints and projected viewport-aware camera fitting |
| 11–14 | Backend instructions, clickable steps, ordered journey overview and viewing modes |
| 15–18 | Same-floor behavior; preserved emergency/assistant flows; mobile gestures and sheets |
| 19–20 | Existing scene/route architecture, cached resources and bounded updates |
| 21–23 | Real browser routes, regressions, actual performance, screenshots and recording |
| 24–25 | Combined report/README; unchanged graph, experiment artifacts and original ZIP |
| 26–28 | Inspected old callouts; compact labels; type-specific opacity and readable clamping |
| 29–32 | Hover/focus/tap details, room highlight, actual exit states, compact route endpoints |
| 33–36 | Distance/floor/step awareness, label priorities, bounded collision placement, transformed anchors |
| 37–39 | Persisted Smart/Minimal/All preferences, single safe tooltip, cleanup and throttling |
| 40–42 | Actual visual inspection, ten additional label PNGs and label architecture documentation |
| 43 | Combined advanced-route and decluttering implementation; no subsequent stage work |

## Remaining limitations

- Collision placement is bounded/local, not a global optimizer or full architectural-occlusion solver. Extremely crowded or arbitrary camera views can exhaust nearby positions; essential information is retained rather than silently discarded. Fit Full Route and Current Step provide clear recovery views.
- Critical 3D anchors outside a manually panned camera frustum cannot be read inside that frustum; existing global emergency text/panels remain available. Faint unrelated architectural context is intentional.
- Entrance/accessibility information absent from the existing model is not fabricated. The two modeled exits are open-perimeter openings, not certified real-world exits.
- The incomplete assistant request without a starting room asks for clarification. Optional live Ollama, physical phones, hardware GPU performance and exhaustive screen-reader behavior were not certified by this work.
- This remains a fictional simulation with manually selected location and the original scientific/safety limitations. No outdoor map, GPS, graph-connectivity change or Stage 9.2 feature was introduced.

## Exact startup and verification commands

From Windows PowerShell, with the existing dependencies installed:

```powershell
cd F:\CampusGuard-AI
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
```

Verification application: **http://127.0.0.1:5182**. API: **http://127.0.0.1:8021**. If the tracked demo is already running, use `check_demo.ps1`; use `stop_demo.ps1` before starting a new isolated instance. Existing databases are retained.

```powershell
cd F:\CampusGuard-AI\backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q . -x '.venv'
cd ..\frontend
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8021'
npm run build
node verify-stage9-1.mjs
node verify-stage9-1-supplement.mjs
node verify-stage9-1-floor-placement.mjs
node verify-stage9-1-step-camera.mjs
node verify-stage8-4.mjs
node verify-stage8-4-confirmation.mjs
node verify-stage8-4-isolation.mjs
node verify-stage8-4-recovery.mjs
node measure-stage9-1.mjs after
```

Run `verify-stage8-4-flows.mjs` first against a fresh demo instance: its existing acceptance assertion requires zero preexisting active sessions. Browser automation uses installed Chrome and software rendering. Recording is optional (`RECORD_STAGE9=1`) and additionally requires Playwright FFmpeg. The original V1.0 release commands remain unchanged.
