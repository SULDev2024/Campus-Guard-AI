# Stage 9.2 — Real Outdoor City Map Integration

Verified development extension, 3 December 2026. Scope stops at Stage 9.2. This is a local fictional safety demonstration with a real outdoor basemap; it is not a deployment at any mapped institution.

## Delivered behavior

The default entry is a real geographical map of Almaty. MapLibre provides streets, buildings, parks, labels, mouse/touch pan and zoom, rotation, compass reset, metric scale, fullscreen and a return-to-Almaty button. Provider attribution remains visible. Education category filters, zoom-dependent clusters, keyboard place selection, hover/focus details and one selected-place panel keep discovery compact.

City Map / Indoor Navigation / Control Center switch between the existing interfaces. The indoor bundle loads only when requested. Each renderer is created once and reused; hidden views suspend rendering. Returning to the city preserves camera and selection. Native indoor mode buttons synchronize the interface URL. Direct links `/?view=indoor` and `/?view=control` remain available.

The fictional North Quad Academic Center is a separate, **unlocated** demonstration record. It has no longitude, latitude or real address and no false marker in Almaty. Its panel explicitly describes the simulation and opens the existing indoor model. Every real institution currently reports **Indoor map not available**. Being mapped does not imply affiliation, installation or endorsement.

## Technology, configuration and licensing

The exact installed dependency is **MapLibre GL JS 6.20.0**. Its ESM worker is emitted locally by Vite, with two map workers. The existing vanilla JavaScript/Three.js/FastAPI architecture remains. Modern ESM, WebGL2 and browser geolocation support are required for the corresponding features.

`frontend/public/map-config.json` contains provider name, HTTPS style URL, initial center `[76.938, 43.245]`, zoom 12.6, maximum zoom 18, and registry URL. The center is a viewport preference, not an asserted institution location. Vite copies this public configuration into `dist`. Edit the deployed copy without rebuilding code, or edit public source and rebuild. Never store secrets there. URLs reject executable protocols, embedded credentials and fragments; HTTP is allowed only at the current local application's origin. An alternative provider must supply a compatible MapLibre **vector** style, appropriate attribution, licenses and CORS. Raster-only readiness was not validated.

The default is `https://tiles.openfreemap.org/styles/liberty`. [OpenFreeMap](https://openfreemap.org/) currently advertises public hosting without API keys, registration or fixed request/view limits, and permits commercial use. This integration has no contractual availability guarantee. Availability and operating policies may change. No mandatory paid API, OSM standard raster tile service, bulk downloader or offline tile package is used. The [official quick start](https://openfreemap.org/quick_start/) documents its MapLibre integration.

Visible attribution credits OpenFreeMap, OpenMapTiles and OpenStreetMap contributors. Preserve it in deployments and redistributed map captures. OSM data is ODbL 1.0: see [OSM copyright and attribution](https://www.openstreetmap.org/copyright). The local education database retains contributor attribution, provenance and ODbL identification; source XML and the generator are supplied to inspect/reproduce the extract. Changed database distributions must meet applicable ODbL obligations.

[OpenFreeMap's license inventory](https://github.com/hyperknot/openfreemap/blob/main/LICENSE.md) identifies MIT infrastructure, BSD/CC BY licensing for relevant OpenMapTiles and Liberty components, OFL Noto fonts and CC0 Maki icons. `frontend/public/map-licenses.txt` links relevant license sources and includes the installed MapLibre distribution's complete license notices. The application links these notices from its privacy disclosure. A different style/provider requires reviewing its own assets and terms.

## Real education registry

`frontend/public/data/education-almaty.json` contains **38 named OSM features: 9 universities, 9 schools, 1 college and 19 campus buildings**. These include actual KazNU, Satbayev University and KBTU source features. This bounded extract is not an exhaustive city directory. Campus buildings may belong to mapped universities: these are 38 features, not 38 distinct institutions.

`data/stage9_2/build_registry.py` generates the snapshot from retained XML obtained through bounded official OSM API requests:

- [Academic-area extract](https://api.openstreetmap.org/api/0.6/map?bbox=76.918,43.22,76.935,43.24)
- [Central-area extract](https://api.openstreetmap.org/api/0.6/map?bbox=76.935,43.25,76.952,43.262)
- [Medical College way 50648754](https://api.openstreetmap.org/api/0.6/way/50648754/full)

Downloads date to 3 December 2026; URLs, SHA-256 digests and feature IDs/versions are recorded in the registry and `registry-summary.json`. Overpass attempts failed; their responses were not used as geographical data. Runtime loads the same-origin snapshot without discovery requests to OSM/Overpass.

Names use actual `name:en` where available, otherwise original source-language names. Addresses appear only where provided by OSM. Complete way geometry supplies a representative bounding-box center, explicitly **not a verified entrance**. Incomplete/unsupported relation geometry was excluded. Each source link identifies the actual OSM feature. No room availability, entrance, accessibility, deployment or real indoor model is invented.

The loader validates unique IDs, finite WGS84 coordinates, projection latitude bounds, categories and canonical OSM source links, and bounds the snapshot to 100 entries. Real records cannot claim the fictional model. Dynamic names use DOM text APIs. Registry failure remains explicit across category changes; a visible retry reloads the data and markers. An existing snapshot can remain usable if a later refresh fails.

## Geolocation and privacy

Startup makes no location request. **My Location** explicitly calls `getCurrentPosition` with a 12-second timeout and no cached one-shot position. The map shows the browser-reported point and geodesic accuracy circle. Accuracy over 250 m is visibly labeled low accuracy. **Follow location** separately enables `watchPosition`; disabling it, clearing location, leaving City Map or hiding the page stops updates. Generation checks discard late callbacks after cancellation. Watch failures clear the watch and point before showing an error.

Denial, timeout, unavailable service, unsupported browser, insecure origin and projection-invalid coordinates have clear messages. **Choose a point** labels manual selection separately, without a fabricated accuracy circle. HTTPS or localhost is required for browser location; see the [Geolocation specification](https://www.w3.org/TR/geolocation/).

Coordinates remain in transient page memory. CampusGuard does not write them to browser storage, backend APIs, assistant prompts, databases or analytics. The browser/OS may use GPS, Wi-Fi, network or other location services outside CampusGuard's control. OpenFreeMap receives IP and tile/style requests for the viewed area; location-centered requests can reveal its approximate area. The interface discloses this. Outdoor location does not identify a classroom or floor.

Automated checks and the current-location screenshot use **Chrome-emulated** longitude 76.938, latitude 43.245, accuracy 30 m; a separate case uses 800 m. Denial uses Chrome permission emulation. The permission screenshot shows the application's denied state, not a native permission dialog. Actual device GPS and physical movement were not verified.

## Errors, offline access and mobile behavior

Configuration, registry and map loading have bounded waits. Failure exposes retry, attribution and an independent indoor entry. Readiness requires actual rendered geography. Partial tile errors and browser offline events show explicit status. Retry reuses the map. Registry failure is distinct from basemap failure and remains visible through filters.

The offline check blocks external HTTPS while leaving the local application/API reachable. Fresh city tiles fail, while the fictional indoor model and an actual same-floor route still work. This does not claim an uncached application works after the local server or entire network becomes unavailable. No service-worker/offline tile cache was added.

At 390×844 the header/cards reflow, category chips scroll, markers have enlarged hit areas, and place information uses a compact sheet. Actual emulated touch pan, pinch zoom, category taps and selection were checked without horizontal overflow. Location controls/status form one stack above the scale/attribution. Reduced motion removes camera animation. Native selects and focusable markers support keyboard access.

## Indoor refinements

Stage 9.1 route modes, smart labels, opacity, physical stairs and emergency restrictions remain. Comfortable spacing is 5.8 m; expanded/mobile automatic spacing is 8 m. Multi-floor fitting uses more horizontal space and a less steep camera direction. Direction arrows are larger. Elevator transition labels use actual adjacent floor metadata. Physical building geometry and backend algorithms were not changed.

A historical assistant-flow test exposed notification text intercepting an orbit gesture above an open mobile assistant. Informational toast text now passes gestures through; dismiss buttons remain interactive. Incident state and emergency restrictions are unaffected.

## Files

- Entry: `frontend/src/bootstrap.js`, `frontend/index.html`.
- New modules: `mapNavigation.js`, `cityMap.css`, `outdoorMap.js`, `mapMarkers.js`, `mapConfig.js`, `buildingRegistry.js`, `geolocation.js` under `frontend/src/modules`.
- Public assets: `frontend/public/map-config.json`, `map-licenses.txt`, `data/education-almaty.json`.
- Bounded indoor edits: `controls.js`, `routeVisualization.js`, `controlCenter.css`.
- Dependencies: `frontend/package.json`, `package-lock.json`.
- Documentation: `README.md`, this report; earlier release instructions retained.
- New verification: `test-stage9-2.mjs`, `smoke-stage9-2.mjs`, `verify-stage9-2.mjs`, `verify-stage9-2-regressions.mjs`, `measure-stage9-2.mjs`, `record-stage9-2.mjs`, `verify-stage9-2-faults.mjs` under `frontend`.
- Evidence: generator, source XML, checkpoint, preservation manifests, logs, results and measurements in `data/stage9_2`.

Original historical scripts and evidence destinations remain intact. The checkpoint captures source before Stage 9.2.

## Actual verification results

- **133/133 backend tests pass**, 15.285 seconds (`data/stage9_2/backend-tests.log`). Python compilation passes (`python-compilation.log`). No backend source was changed.
- **8/8 new Node tests pass** (`frontend-unit-tests.log`): registry/config validation, no unsolicited geolocation, cancellation, denied/unavailable/timeout, insecure/unsupported environments, accuracy and watch cleanup.
- **Production build passes**, Vite 8.4.0, 52 modules, 601 ms (`frontend-build.log`). The large-chunk warning remains visible; it was not suppressed. JavaScript syntax checks pass (`javascript-syntax.json`).
- **12 grouped outdoor browser checks pass**, no recorded primary-page console/page errors (`browser-results.json`). These cover actual unmocked tiles, attribution, all education categories, mouse gestures, compass, fullscreen, place/source details, keyboard focus, emulated location/accuracy/watch cleanup, view restoration, hidden renderers, real multi-floor route geometry, Control Center/sensors/evaluation, denial/manual selection, external-network failure/retry, actual emulated touch pan/pinch and registry/configuration errors. A focused follow-up with an otherwise valid configuration and executable style URL also passes (`config-registry-browser.json`).
- **All 9 historical browser suites pass** (`legacy-regressions.json`): Stage 9.1 main, supplement, floor placement and step camera; Stage 8.4 main, assistant flows, confirmation, isolation and recovery. Coverage retains normal/emergency navigation, disaster detection, dynamic rerouting, no-route behavior, accessibility assistance, assistant confirmation/read-only rules, smart labels, floor spacing and scientific evaluation.
- Historical suites run ephemeral copies with only the intended indoor deep link, lazy-load-safe connection wait, current spacing presets and separate evidence destinations. Functional assertions remain. Initial startup timing failures and a transient mobile toast interception were investigated; the final assistant-flow suite passes after the gesture fix. A first GPS emulation run rapidly changed watch inputs and received a real browser unavailable error; the final check separates accuracy requests from a stable watch. No failure was converted into a claimed pass.
- No physical GPS/device tests, native OS prompt capture, production multi-user load or hardware-GPU performance claim is made. Expected network errors are deliberately induced on the failure-test page; their presence is part of that case, not a production console-cleanliness claim.


## Measured performance

Three fresh browser contexts, Chrome **158.0.8127.89**, 1440?900, **SwiftShader software GPU**, local production preview; network tile caching/provider latency vary. `data/stage9_2/performance.json` contains each run and asset sizes. Measurements did not overlap other browser suites.

| Measurement | Three actual runs |
|---|---|
| Navigation to map-ready plus loaded tiles | 2759, 2086, 2674 ms |
| Map constructor to rendered geography | 2387, 1557, 1860 ms |
| First indoor entry to rendered frames | 1294, 1387, 1660 ms |
| Indoor lazy initialization | 981, 1181, 1348 ms |
| Map frames during instrumented drag episode | 9.47, 8.09, 6.08 FPS |
| Main-page JS heap, outdoor only | 20.28, 20.0, 19.88 MiB |
| Main-page JS heap, both initialized | 23.06, 23.03, 22.97 MiB |
| Main-page JS heap after repeated switches | 27.6, 25.78, 24.84 MiB |
| Hidden map / hidden indoor frames over 700 ms | 0 / 0 in every run |
| Canvases after repeated switching | 2 in every run: one map, one indoor |
| Registry markers after switching | 38 in every run |

The drag metric is rendered frames divided by the measured scripted interaction interval, including Playwright scheduling and 40 ms input waits; it is not a hardware display benchmark. Software rendering is visibly limited. Heap figures are Chrome main-page `performance.memory` samples, without forced GC; they exclude worker heaps/GPU allocations and do not prove leak freedom. Switching did not duplicate canvases or markers, but measured heap increased during use.

The old Stage 9.1 dist contained **782,435 bytes** of JavaScript; the complete new dist contains **2,479,601 bytes** (+1,697,166), including the local map worker. Principal assets are the map module **1,124,766 bytes** (305,951 gzip), worker **556,195** (160,239 gzip), unchanged Three.js engine **595,850** (147,025 gzip), indoor main **140,832** (38,643 gzip), and entry **20,453** (7,709 gzip). Raw/gzip measurements use local file contents, not an assumption about server compression. Map CSS is 71,339 bytes. The map dependency adds real download cost. The default city entry avoids loading/initializing Three.js until indoor entry; recorded initial JS resource lists confirm the split. The public 38-feature registry avoids runtime POI crawls.


## Actual screenshots and recording

All captures are actual application screenshots in `screenshots/`, visually inspected. Successful map captures wait for tiles and camera settling; network error is deliberately induced. The contact sheet in `data/stage9_2/final-screenshot-review.jpg` is a diagnostic overview only.

| Capture | Evidence |
|---|---|
| `stage9.2-outdoor-map-almaty.png` | Default Almaty geography |
| `stage9.2-city-map-desktop.png` | Desktop controls and attribution |
| `stage9.2-university-markers.png` | University filter |
| `stage9.2-school-markers.png` | School filter |
| `stage9.2-building-information.png` | KBTU source information; indoor unavailable |
| `stage9.2-location-permission.png` | Browser-emulated denial |
| `stage9.2-current-location.png` | Emulated 30 m accuracy |
| `stage9.2-demonstration-building.png` | Explicit fictional, unlocated demo |
| `stage9.2-indoor-map-transition.png` | Actual multi-floor indoor route |
| `stage9.2-return-to-city-map.png` | Restored view/selection |
| `stage9.2-mobile-city-map.png` | 390×844 responsive map |
| `stage9.2-network-error.png` | Blocked external map requests |

Actual browser recording: `data/stage9_2/stage9.2-city-indoor-demo.webm` (**28.6 seconds**, 8,849,056 bytes). It shows initial loading, real Almaty, Satbayev source selection, the explicitly fictional demo, an actual 306?101 stairs route and return to the city. Frames were inspected using `video-review.jpg`; `video-metadata.json` records duration/size. No screenshots or geographical scenes were synthesized.

## Preservation

`data/stage9_2/preservation-before.json` and `preservation-after.json` compare SHA-256 for **72 scientific artifacts plus the original ZIP**. All 73 match. Backend Python source and `frontend/src/data/building.json` also match the development checkpoint. Scientific outputs were not regenerated or replaced.

`CampusGuard-AI-Hackathon-Submission.zip` remains:

`EC940F99B74DB92E53D949AD6B63BD23A367D1C7D5041BF5C3D1A509C646BD00`

Demo restart uses the existing tracked process/fresh GUID database mechanism, retains old databases, and does not terminate unrelated processes. A fresh retained demo database supplied the historical zero-active-session precondition.

## Startup and verification URL

Dependencies are installed in this workspace. Check an existing tracked instance:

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

The script builds current source and starts **http://127.0.0.1:5182**, with API **http://127.0.0.1:8021**. It refuses occupied ports/live tracked instances. To rebuild an already-running preview, run `npm run build` from `F:\CampusGuard-AI\frontend` and reload. For a clean retained database:

```powershell
cd F:\CampusGuard-AI
.\scripts\stop_demo.ps1
.\scripts\start_demo.ps1
```

First-time installation and manual two-terminal fallback remain in README/`DEMO_SCRIPT.md`. Fresh basemap data requires internet; no API key is required.

Run integration suites sequentially against a fresh demo:

```powershell
cd F:\CampusGuard-AI\frontend
node --test test-stage9-2.mjs
npm run build
node verify-stage9-2.mjs
node verify-stage9-2-regressions.mjs
node measure-stage9-2.mjs
node record-stage9-2.mjs
```

Historical flow verification changes simulated incidents and ends its created sessions; it requires zero pre-existing active sessions. Measurements should not overlap browser workloads. Recording requires a reset/non-shaking simulation and clearance through existing API/UI. Tests use installed Chrome and Playwright.

## Remaining boundaries

The bounded snapshot may age and is not a verified admissions, entrance, accessibility or occupancy directory. The basemap requires service availability, CORS, internet and modern graphics. Alternative styles and physical-device touch/GPS need separate deployment validation. Software-GPU measurements do not establish mobile-device frame rates or production capacity. No real indoor model, indoor positioning, real sensors, certified guidance, institutional installation or real responder dispatch is claimed.

Outdoor destination search, walking/driving routes, combined indoor–outdoor routing, assistant outdoor routing and Stage 9.3 are not implemented. Existing blocked-exit handling, shaking suspension, no-route behavior and confirmation requirements remain enforced.
