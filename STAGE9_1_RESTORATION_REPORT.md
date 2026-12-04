# Stage 9.1 restoration — CampusGuard AI

Current development direction: **Intelligent Campus Safety and Indoor Navigation**. Restoration returns the completed Stage 9.1 indoor experience, rather than the Stage 8.4 interface. No subsequent development stage was started.

## Reason and restoration reference

The project is focusing on intelligent campus safety, accessible 3D indoor navigation, virtual sensors, disaster detection and dynamic emergency evacuation. The experimental city-map entry and browser location workflow have therefore been retired.

Source, dependencies, startup scripts, README, Stage 8.4/9.1/9.2 reports, browser evidence and scientific outputs were inspected before changes. There is no `.git` repository, history, tag or branch in this workspace. No Git reset was performed.

The reliable reference is `data/stage9_2/development-checkpoint.zip`, created immediately before Stage 9.2. It contains **105 files**, including the completed `smartLabels.js`, advanced `routeVisualization.js`, bootstrap, dependency locks, physical building, backend Python source and Stage 9.1 report. It is distinct from the older pre–Stage 9.1 source checkpoint. Inspection showed the outdoor entry/configuration/dependency changes and three independent indoor presentation edits; the exact comparison is in `data/stage9_1_restoration/checkpoint-audit.json` and `checkpoint-diff.txt`.

Restoration was selective: the bootstrap, HTML baseline and dependency manifests came from this completed Stage 9.1 reference. Existing indoor modules were retained, with the independent corrections described below. No unrelated source or user file was blindly replaced.

## Recoverable backup and history

Before removing or restoring any application file, a ZIP of the current Stage 9.2 source, configuration, dependencies' manifests, built application, scripts, reports, active tests and Stage 9.2 evidence was created:

`data/stage9_1_restoration/stage9_2-recoverable-backup.zip`

**310 files; 21,462,901 bytes. SHA-256:**

`F7AD407AB22B80620A3B8DABC30E5A6C949A647FD00CB9DC6B7DDF92F6563CF5`

The digest above is also recorded without formatting in `backup-manifest.json`. Every archived member was read back and compared with its source SHA-256, and ZIP CRC verification passed. The backup includes all active source/configuration files, including changes that would otherwise be uncommitted; this workspace has no Git index. Installed `node_modules`, Python virtual environments and caches are reproducible dependencies and were excluded. Large pre-existing databases, scientific artifacts, submission contents, screenshots and older stage evidence remain in place and are covered by preservation manifests, rather than being removed or regenerated. Current demo log/state files were also captured before the startup checks could overwrite them.

To recover the experimental implementation later, verify the manifest digest and extract this backup into a **separate empty recovery directory**. Install its frontend dependencies from its lockfile and recreate a Python environment from its requirements. The preserved `evaluation_results` and submission/evidence directories can be copied separately if a complete historical demonstration is needed. Do not overlay the restored working application or replace the original submission ZIP. Recovery was validated by archive readback/hashes, not by starting a second recovered deployment.

The historical `STAGE9_2_REPORT.md`, all earlier reports and existing screenshots/evidence remain intact. Outdoor-specific frontend scripts were copied and hash-verified into `data/stage9_2/archived-frontend` before removal from the active frontend. The backup contains the actual outdoor modules/assets as well.

## Removed active functionality and files

Removed from `frontend/src/modules`:

- `mapNavigation.js`, `outdoorMap.js`, `mapMarkers.js`, `mapConfig.js`.
- `buildingRegistry.js`, `geolocation.js`, `cityMap.css`.

Removed public assets: `frontend/public/map-config.json`, `map-licenses.txt`, `data/education-almaty.json`. The production build was regenerated, removing stale map bundles and copied public map files from `dist`.

This removes City Map, external basemap/style/tile requests, real-place registry/markers/category filters, place panels, outdoor privacy controls, map camera controls, manual geographic points, browser GPS/watch handling and city-to-indoor switching. There were no outdoor-specific backend endpoints, Python dependencies or environment variables to remove. The unchanged local API/WebSocket proxy remains necessary for campus systems.

**MapLibre GL JS and its exclusive transitive packages were removed.** `package.json` and `package-lock.json` match the completed Stage 9.1 checkpoint. The installed frontend retains Three.js 0.187.0, Vite 8.4.0 and Playwright 1.65.2. An initial offline dependency reinstall encountered a native binding locked by the running preview; only the tracked demo processes were stopped, then the cached reinstall succeeded. The initial failure is retained in `dependencies-locked-file.log`.

Seven map-specific scripts were archived: `test-stage9-2.mjs`, `verify-stage9-2.mjs`, `verify-stage9-2-faults.mjs`, `verify-stage9-2-regressions.mjs`, `smoke-stage9-2.mjs`, `measure-stage9-2.mjs`, `record-stage9-2.mjs`. No core test was removed. Historical scripts remain byte-for-byte intact in the archive and backup.

`source-changes.json` lists every restoration target. `checkpoint-comparison-after.json` records **97 reference files unchanged**, including backend source, building geometry and smart-label implementation. The eight differences are the README, HTML branding, subtitle text in three existing entry/shell/refinement files, and the three intentionally retained indoor corrections.

## Restored entry and identity

The original bootstrap loads the indoor application directly, with its existing recoverable WebGL/loading-error message. Student Navigation is the initial interface, displaying the 3D fictional North Quad Academic Center. The primary tabs are **Student Navigation** and **Control Center**. There is no City Map tab or global city state.

The CampusGuard AI logo/light interface remain. The subtitle and page title use **Intelligent Campus Safety and Indoor Navigation**. Metadata and noscript text are campus-focused. README now identifies the restored development version and labels Stage 9.2 as historical, while preserving the earlier release instructions.

## Preserved Stage 9.1 and core systems

The existing Route View retains automatic floor separation, intermediate-floor context, adjustable spacing, architectural cutaways, transparent/low/normal walls, thick green walking lines, white outlines/arrows and blue physical staircase/elevator transitions. Fit Full Route, selected instructions, Previous/Next Step, floor journey overview, Full Route/Current Step/Single Floor/Normal Building and route clearing remain shared by normal, assistant and emergency guidance.

Smart/Minimal/All Labels, compact endpoint/exit pins, adaptive opacity, hover/focus/touch details, priority/collision handling, distance-aware density and fully opaque critical warnings remain. The old oversized callouts were not restored. The physical three-floor, eighteen-classroom building, stairs, elevator, restrooms and modeled exits remain unchanged; no entrance metadata was invented.

The backend remains unchanged: NetworkX/Dijkstra indoor routes, accessibility preferences, 90 virtual sensors, WebSocket telemetry/history/failure handling, hybrid rules/Isolation Forest detection, incident state, dynamic evacuation, closure/no-route states, assistance and shaking/clearance policies. The offline assistant, explicit persistent-action confirmation, administrator read-only assistant behavior, Control Center and saved scientific dashboards are retained.

### Retained independent indoor corrections

- `controls.js` / `routeVisualization.js`: Compact 2.8 m, Comfortable 5.8 m and Expanded 8 m; mobile automatic expansion uses 8 m. These are display offsets and do not change graph distances.
- More horizontal full-route fitting and a less steep camera direction keep the complete journey legible.
- Larger directional arrows and elevator labels containing actual departure/arrival floors improve route reading.
- `controlCenter.css`: informational notification text passes pointer gestures through to the underlying view; dismiss buttons remain clickable. No warning content or emergency policy was removed.

These changes contain no dependency on outdoor geography. Historical Stage 9.1 report values of 4.6/7 m describe its initial presets; the retained visual corrections above are the only intentional presentation evolution.

## Actual automated, browser and lifecycle verification

- **133/133 backend tests pass in 13.160 seconds**: `data/stage9_1_restoration/backend-tests.log`. Python compilation exits 0: `python-compilation.log`.
- **Frontend production build passes**: Vite 8.4.0, 42 modules, 265 ms in the captured build (`frontend-build.log`). The existing Three.js >500 kB chunk advisory remains visible; the threshold was not raised. Final restart also rebuilt successfully. The installed package tree contains no MapLibre; `active-outdoor-audit.json` finds no outdoor references in active source, public assets or generated output.
- **All ten historical browser suites pass**: Stage 9.1 main, supplement, floor placement, step camera; Stage 8.4 main, assistant flows, confirmation, session isolation, recovery; and the continuous 18-step rehearsal. See `regressions.json` and each suite's log. Core test sources remain unchanged. Route fitting, transitions, compact label hover/focus, density, collision handling, opacity, touch orbit, warnings, confirmations, restrictions, reconnection and no-route behavior retain their original assertions.
- The first isolation run sampled an empty renderer during an authoritative selected-session refresh. The recorded trace contained the selected room 106 and temporary blank states, without a student-room replacement. The unchanged test passed on rerun. Initial failure/result files are preserved as `isolation-initial-failure.*` and `regressions-initial.json`; this timing sensitivity was not hidden or bypassed. Existing safety behavior clears guidance while invalidated data is being refreshed.
- **The additional offline restoration run passes 12 grouped checks**, with zero recorded page/console errors and ten actual normal-route calculations (`rehearsal-results.json`, `required-routes.json`, `restored-browser-status.json`). It exercises 306→101, 101→306, 201→306, 306→201, 101→106 and 201→206, plus staircase, elevator-preferred and step-free variants, expanded spacing, clear, mobile layout and the complete emergency demonstration.
- **Lifecycle passes** duplicate-start refusal, stopping all tracked processes including Python worker, previous database retention, occupied-port refusal while an unrelated test listener remains bound, and a clean fresh database after startup from another directory. See `lifecycle.log` / `lifecycle-results.json`. Only the output destination was adapted in an ephemeral copy of the original lifecycle script; the script/assertions remain unchanged.
- Final tracked shutdown/start/check also pass (`final-shutdown.log`, `final-startup.log`, `final-health.log`). `final-running-state.json` confirms normal simulation, 90 sensors, zero active incidents and zero active sessions. Old GUID databases are retained. The application is left running.

## Offline verification

`verify-restored-campus.mjs` reuses all assertions from the original 18-step rehearsal, adds the explicit restoration/required-route checks, blocks every non-local browser HTTP request and instruments browser geolocation calls. The local application and API remain reachable; no external service is substituted or mocked to supply successful core results.

The actual run starts directly in Student Navigation, renders the 3D building, calculates the required indoor routes, uses the deterministic assistant, displays live sensors and Control Center, detects a sensor-driven Room 203 simulated fire, shows hazards, calculates an upper-floor emergency route, closes its used staircase through the native UI, observes a real route-version increase/alternate staircase, closes both stairs for an explicit no-route state, requests local step-free assistance, loads scientific evaluation, and resets simulated state without deleting history.

`offline-network.json` records **zero external requests and zero geolocation calls**; all recorded WebSockets target local sensor, incident and emergency endpoints. `active-outdoor-audit.json` also confirms no mapping code/config/assets in the active application or dist. No replacement map provider exists.

This verifies independence from external services after dependencies are installed, with the local server/API running. It does not claim browser operation without a reachable local server, a cached first-time install, or a system-wide packet-capture audit. Optional live Ollama and real hardware remain outside this check.

## Scientific and historical preservation

The final `preservation-after.json` compares all **700 pre-existing historical/scientific/report/submission/screenshot files** recorded before restoration. **699 are byte-for-byte unchanged**; the sole expected difference is the main README, updated as requested. Historical reports, submission content, older screenshots, raw evaluation data and prior verification evidence are unchanged.

All **72 scientific artifacts match SHA-256, with zero mismatches**. They were not regenerated. The original V1.0 submission ZIP also matches:

`EC940F99B74DB92E53D949AD6B63BD23A367D1C7D5041BF5C3D1A509C646BD00`

`unrelated-source-preservation.json` additionally confirms **261 backed-up files unchanged**, excluding only the explicitly restored/removed/branding files, regenerated `frontend/dist`, and mutable demo log/state files. There are no unexpected source differences. Backend algorithms and physical building geometry match the completed Stage 9.1 checkpoint.

## Actual screenshots and recording

All 14 requested images are actual application captures from the external-request-blocked run. Their dimensions and hashes are in `data/stage9_1_restoration/screenshots.json`. Desktop entry, route and mobile images were inspected directly; the entire set was inspected through `screenshot-review.jpg`. The review sheet is a derived diagnostic, not a replacement for the actual PNGs.

- `screenshots/restored-student-navigation.png`
- `screenshots/restored-3d-building.png`
- `screenshots/restored-route-306-101.png`
- `screenshots/restored-expanded-floor-spacing.png`
- `screenshots/restored-smart-labels.png`
- `screenshots/restored-accessible-navigation.png`
- `screenshots/restored-sensor-monitoring.png`
- `screenshots/restored-fire-detection.png`
- `screenshots/restored-emergency-evacuation.png`
- `screenshots/restored-dynamic-rerouting.png`
- `screenshots/restored-campus-assistant.png`
- `screenshots/restored-control-center.png`
- `screenshots/restored-scientific-evaluation.png`
- `screenshots/restored-mobile-navigation.png`

Additional actual no-route, assistance, hazard and historical-suite captures remain alongside these. No screenshot was synthesized.

A **60-second actual browser excerpt** is saved as `data/stage9_1_restoration/restored-campus-short.webm` (10,855,815 bytes), showing indoor routing and interface interactions. Decode verification exits 0. A longer 120.56-second capture is in `restored-campus-demo.webm`, with sampled frames inspected in `video-review.jpg`. The browser's raw recording had an incomplete WebM container ending; it is preserved as `restored-campus-browser-raw.webm`. The longer playable file and short excerpt were remuxed from valid original packets without synthesizing frames. The recording is supplementary evidence, not a claim that its final frame covers every completed check. See `video-*-metadata.json`, `video-remux.log` and `video-short-validation.log`. The recorder now closes its context and awaits `video.saveAs` before closing the browser; a focused capture verifies finalized duration (`recorder-finalization-check.json`).

## Startup commands and final URL

Dependencies are installed in this workspace. For an existing tracked instance:

```powershell
cd F:\CampusGuard-AI
.\scripts\check_demo.ps1
```

If stopped:

```powershell
cd F:\CampusGuard-AI
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
```

The application is **http://127.0.0.1:5182**; the API is **http://127.0.0.1:8021**. Stop only the tracked instance using `.\scripts\stop_demo.ps1`. A subsequent start retains old databases and creates a fresh GUID database. The script builds source, binds loopback, rejects occupied ports and checks PID creation time before stopping any process.

First-time dependency installation and manual startup remain documented in README/`DEMO_SCRIPT.md`. Network access can be needed to install dependencies initially; normal core operation after installation uses only the local application/API.

Reproduce restoration checks sequentially against an isolated demo:

```powershell
cd F:\CampusGuard-AI\backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q main.py dashboard.py assistant detection emergency evaluation navigation sensors tests
cd F:\CampusGuard-AI\frontend
npm run build
node verify-restoration-regressions.mjs
node verify-restored-campus.mjs
```

The historical assistant-flow suite requires zero pre-existing active sessions. Integration checks change simulated state; they must not be run against a real deployment. The runner preserves original assertions and source files, adapting only retained spacing values, a null-safe startup wait and new evidence destinations. It writes new results without overwriting historical evidence. Browser checks use installed Chrome/Playwright and SwiftShader, not a hardware-GPU/device claim.

## Remaining limitations

This remains a fictional demonstration with virtual readings and synthetic scientific scenarios. Real emergency safety, production authentication/authorization, physical indoor positioning, deployment-specific accessibility and emergency-service dispatch are unestablished. Mode/step/location selection is manual. Upper-floor step-free evacuation retains the documented assistance limitation rather than fabricating an elevator escape. Optional live Ollama was not verified. No real university installation or physical GPS/device testing is claimed.

The local application/API must be reachable. An uncached app does not run after its local server disappears; no new service-worker capability is claimed. Historical measured limitations/failures and scientific results remain preserved. No new features, replacement map provider, GPS tracking or subsequent stage were introduced.
