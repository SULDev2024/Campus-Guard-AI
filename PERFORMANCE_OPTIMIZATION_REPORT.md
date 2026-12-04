> Publication note: historical measurements below are unchanged. Older local-only evidence paths are shown as code; use the [restored screenshot gallery](docs/SCREENSHOTS.md) for public application captures. Original report copies are retained in the local publication backup.

# CampusGuard AI: Stage 8.3 performance optimization

## Measured outcome

Normal rendered FPS changed from 4.40 to 9.59; multi-floor route FPS changed from 2.93 to 7.43. Both remain limited by the software-GPU test environment. Total JavaScript changed from 735,432 to 764,318 bytes, and initial JavaScript from 707,799 to 722,813 bytes. The byte-size increase is retained as an optimization tradeoff, not described as a reduction.

## Methodology

Before measurements were captured from the existing Stage 8.2 production build, archived in data/stage8_3/before-dist, before interface changes. After measurements use the latest production build. Both use the same installed Chrome channel, headless mode, SwiftShader, 1440 x 900 viewport, default device scale, the same local FastAPI instance, production preview server and five scenario operations. The isolated server uses seed 701 and data/stage8_3-review.sqlite3. No demonstration database is used for these checks.

Three navigations record DOMContentLoaded, browser load event and wall time from navigation dispatch until the real Three.js renderer frame counter exceeds one. The bootstrap now dynamically imports the application, so DOM/load events can precede 3D initialization; they are retained in raw data but are not treated as evidence that the building became usable sooner. The wall-to-building measure includes browser automation/polling and initialization. First navigation and subsequent cached navigations are all retained.

Following a 500 ms warm-up, each rendering condition has three requested two-second windows. The actual elapsed monotonic browser time is the denominator; automation or rendering delays can make windows longer. Frame counts use renderer.info.render.frame, not requestAnimationFrame callbacks. Conditions: normal building, real mouse camera drag, exploded-floor toggles every 450 ms, an actual room-101 to room-306 route, and a real emergency-session staircase closure with replacement guidance. Shadows, renderer cap and materials are the delivered settings, not a measurement-only quality switch. Rendering remains capped at 30 Hz, pauses when hidden, and is measured with software graphics. Scenario order and viewport are identical, while the backend's normal telemetry, CPU scheduling, caches and thermal state evolve.

Total JavaScript is the sum of every emitted .js file. Initial JavaScript is the sum of actual .js response bodies requested during initial student boot, before administrator pages or the assistant are opened. Largest chunk is an emitted file size, not a download reduction. Gzip figures use the same Node zlib default compression in both runs; they are estimates of compressed payloads, not network transfer/header measurements, and can differ from Vite's displayed gzip estimates. No Vite warning threshold was increased. Main CSS/assistant CSS sizes and exact file names are recorded in the build log.

Heap bytes from performance.memory are retained as optional raw Chromium diagnostics only. They are shared/approximate and not sufficient to claim a memory reduction or prove absence of leaks. There is no production load, field-device, battery, assistive-technology certification or real-world safety validation. These descriptive samples do not support statistical-significance or population confidence claims.

## Exact bundle comparison

| Metric | Before (bytes) | After (bytes) | Change (bytes) |
|---|---|---|---|
| total_js | 735432 | 764318 | 28886 |
| largest_js | 707799 | 595858 | -111941 |
| initial_js | 707799 | 722813 | 15014 |
| total_gzip | 186886 | 197055 | 10169 |
| initial_gzip | 177032 | 182080 | 5048 |

The shared Three.js renderer chunk is a cache boundary for a rarely changing dependency, not deferred 3D code: the initial student view still requires it. The assistant is genuinely deferred until requested. Administrator pages and scientific results remain lazy-loaded. There is no new charting library; operational charts are native SVG/canvas and research plots remain saved PNG/SVG. The rendering engine remains above the 500 kB advisory; this is reported explicitly.

## Actual rendering statistics (FPS)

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

Measured rendering comparison (local historical evidence: `data/stage8_3/rendering-comparison.png`)

## Time until the building renders

| Phase | n | Mean ms | Median ms | SD ms | P95 ms | Min ms | Max ms |
|---|---|---|---|---|---|---|---|
| before | 3 | 5531.667 | 5879.0 | 1806.223 | 7013.0 | 3577.0 | 7139.0 |
| after | 3 | 2674.667 | 1938.0 | 1518.516 | 4172.7 | 1665.0 | 4421.0 |

## Implemented renderer changes

- Static architectural boxes are merged by compatible material within each floor. Selectable rooms and core identities are retained; original vertices/positions come from building.json. Repeated box geometries are reused.
- Matte Lambert architectural materials replace unnecessarily expensive physically based shading for this untextured architectural model. Shadows remain, with a 1024-pixel static cache refreshed when geometry changes.
- Vertical route buffers update when floor positions change; they are not rebuilt on every stationary frame. Line resolutions follow container ResizeObserver changes, including interface switches.
- Sensor state changes update one marker; a batch no longer causes repeated 90-marker passes or needless material program invalidation. Sensor geometries are shared, and hidden legacy lists skip unnecessary rebuilding.
- Material cloning is per unique material per floor rather than per architectural object, preserving floor-specific transparency. Architectural label overlap is reduced without hiding hazard or current-route labels.
- Pixel ratio is bounded to 1.5 (both comparison desktop runs used scale 1); preserved drawing buffers are disabled. Renderers pause out of view and repaint on re-entry. Geometry/material disposal and resize-listener cleanup are provided.

## Limitations and preserved results

Three repeated rendering windows per condition and three navigations; descriptive single-machine results.

Backend normal scenario reset; telemetry state evolves, and background CPU/thermal/cache conditions are not fully controlled.

Software graphics do not predict hardware GPU frame rate.

Delivered model framing, materials and shadow resolution changed; these are matched task-level application measurements, not an isolated shader microbenchmark.

performance.memory is Chromium-specific approximate heap telemetry; no cross-run memory reduction or leak claim.

Scientific artifact files checked: 72. Hash mismatches: 0. Stage 8.2 data, charts, failure cases and methodology were not regenerated for this presentation.

## Environment

```json
{
  "os": "Windows-11-10.0.26200-SP0",
  "python": "3.12.10",
  "node": "v22.19.0",
  "browser": "158.0.8127.89",
  "gpu": "SwiftShader; headless Chrome",
  "viewport": {
    "width": 1440,
    "height": 900
  },
  "hardware": "{\n    \"Model\":  \"Latitude 7300\",\n    \"TotalPhysicalMemory\":  16985051136\n}\n{\n    \"Name\":  \"Intel(R) Core(TM) i7-8665U CPU @ 1.90GHz\",\n    \"NumberOfCores\":  4,\n    \"NumberOfLogicalProcessors\":  8\n}\n"
}
```

## Reproduction

Start the isolated API/production-preview commands in STAGE8_3_REPORT.md, then run from frontend:

```powershell
node measure-stage8-3.mjs after http://127.0.0.1:5180
```

For a fresh historical comparison, start a second Vite preview with `--outDir ../data/stage8_3/before-dist --port 5181 --strictPort` and the same API target, then `node measure-stage8-3.mjs before http://127.0.0.1:5181`. This intentionally replaces the corresponding measurement JSON. The original delivered measurements are saved in before-measurements.json and after-measurements.json.
