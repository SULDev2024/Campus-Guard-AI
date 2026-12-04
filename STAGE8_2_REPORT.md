# Stage 8.2 implementation report

Scientific evaluation only; Stage 8.3 redesign was not started.

## 1. Completed functionality

Modular reproducible routing, dynamic-session, synthetic detection, frozen assistant, API/WebSocket and actual browser benchmarks; raw CSV/JSON, source hashes, scientific PNG/SVG charts, generated academic/pitch reports, and a read-only Analytics research section. Existing production algorithms and parser were not tuned.

## 2. Files created or modified

Created `backend/evaluation/` modules: config, fixture, scenarios, baselines, metrics, routing_benchmark, detection_benchmark, assistant_benchmark, performance_benchmark, visualization, reporting, routes and run_all; frozen assistant_dataset.json/.sha256; backend/tests/test_evaluation.py; frontend/src/modules/evaluationResults.js; frontend/verify-stage8-2.mjs and the read-only final capture helper frontend/capture-stage8-2.mjs. Modified backend/main.py to register read-only results, frontend controlPages.js to lazy-load results, main.js to expose the existing renderer frame counter in diagnostics, style.css with additive result styles, requirements.txt with Matplotlib, and README.md. Generated evaluation_results/, five screenshots and these reports. No routing/detection policy or assistant parser files were changed.

## 3. Experimental methodology

This evaluation uses the canonical fictional building and actual application services. Routing baselines are evaluation-only; no baseline endpoint or student guidance was added. All databases are temporary files under evaluation_results/raw, with cleanup on exit. The application benchmark launches its own Uvicorn/Vite processes on available loopback ports and stops only those subprocesses. It never points at the demonstration database. There is no paid API, dataset download or live Ollama dependency.

A: distance-optimal Dijkstra over the normal navigation graph, with ordinary elevators removed to match emergency mobility, graph enabled/blocked flags honored, the same source and exit candidates, and the same accessibility profile. A intentionally ignores hazard evidence and retains its original path. B: actual initial emergency graph policy and weighted Dijkstra, with the same mobility and congestion assumptions, retaining its initial path. C: actual EmergencyService.route, with production occupancy-derived congestion disabled only inside a scoped evaluation patch for the primary hazard experiment. A/B do not auto-reroute by definition; this is their experimental distinction, not an inferior shortest-path implementation. Separately labeled congestion cases apply the same modeled load to B/C; A remains distance-only. Accessibility cases apply the same step-free edge rules to all methods. Upper-floor step-free requests have no ordinary-elevator escape fallback.

Nineteen scenario families include normal operation; room/corridor fire policy evidence; separate staircase and exit closures; new hazards; sequential restrictions; both stairs/exits closed; congestion; missing/stale evidence; ground/upper step-free requests; active shaking; post-event assessment; and recovery. Sources span all 18 rooms and all three floors, except ground/upper accessibility strata. Hazard-policy inputs are controlled evidence, not claimed sensor-detected fires. The independent policy oracle explicitly checks graph connectivity, blocked/disabled flags, high/critical/unavailable edges, elevators, accessibility and global guidance pauses without calling the production filter. Correct no-route is distinguished from false unavailability and exceptions. Available distances are never replaced with zero for missing routes.

Routing execution timing starts immediately before baseline computation or EmergencyService.route and ends on return; retained baselines have null recalculation timings. Three warm-up calls precede timing. The dynamic session experiment installs a restriction, starts perf_counter, calls actual refresh_sessions, and records invalidation/update broadcast entry. It includes synchronous service work and SQLite session persistence but no intentional waiting; it is not network or frontend latency. Each of five sessions receives two restrictions: close its currently used staircase, then close the remaining staircase. Versions and invalidation-before-update ordering are recorded. Browser testing separately delays an actual older REST response, closes the real emergency WebSocket, and observes rendered route removal/reconnection; these are controlled reliability checks, not a packet-loss study.

Distance is physical graph-edge length in meters. All evaluation methods use 1.0 m/s ordinary walking and 0.72 m/s stairs for comparable emergency travel-time estimates; production normal-navigation timing uses its separate documented 1.25 m/s assumption. Emergency responses round distance to 0.01 m and time to integer seconds; baseline raw values retain precision. Small matched differences near zero reflect rounding, not a path improvement. Costs are artificial equivalent-meter risk/congestion penalties, not casualty probabilities or crowd measurements.

Isolation Forest training uses 2,000 seeded normal vectors per model (training seed 42, estimator seeds 42/43). Evaluation feature vectors use seeds 701, 1701 and 2701 and independently generated normal samples at each seed+1. Seed 701 reproduces the historical 1,080-observation distribution without overwriting its report. Labels never enter feature vectors. Normal/outlier samples assess environmental and vibration outlier tasks separately. Continuous negative decision-function scores support ROC-AUC and average precision; pooled scores combine two uncalibrated model outputs and should be interpreted cautiously.

Incident evaluation uses 12 sequence types per seed, independent sequence RNG seed = 100*seed + category_index + 10000, and a fresh preprocessor/rule/incident state for every method/sequence. Normal is 180 synthetic seconds per seed; other sequences are 65 seconds, including 10 pre-event seconds, 20 event seconds and recovery. A patched evaluation clock preserves one-second telemetry timestamps while accelerating computation. Production estimator predictions are batched on collected feature vectors then replayed through the unchanged scoring/persistence logic; a regression test confirms equivalence with single-sample scoring. The same telemetry is paired across rules-only and hybrid. Rules-only removes model scores/events in the evaluation fixture; production detection is unchanged. Isolation Forest alone is evaluated as an outlier detector, never assigned fire/earthquake classes. Consequently no invalid three-way incident-classification score is reported. Corroboration/persistence classify disasters; model events can flag environmental/isolated-vibration anomalies. Missing/stale/offline readings are validated as data quality, never imputed to zero. Sudden uncorroborated temperature/vibration spikes are not labeled disasters.

The assistant dataset is 111 manually specified English requests, frozen as JSON plus SHA-256 before the first benchmark. Expected intents, scoped semantic entity slots, tool, frontend action, clarification and setup utterances are specified per case. No parser changes were made from evaluation failures. Exact task success requires intent, annotated entities, exact tool/action lists, required clarification and supported actual data checks to match; a plausible reply is insufficient. Action lists are backend dispatcher outputs, with representative actual browser execution checked separately. Entity precision/recall are scoped to 125 annotated target slots, excluding redundant derived room references; they do not establish unrestricted NER accuracy. Conversation isolation and preparation/verbal confirmation/explicit confirmation/replay behavior are separate checks. Blocking normal-route guidance is judged by emitted visual actions, since a retained diagnostic normal-path payload is not itself displayed emergency guidance.

HTTP uses sequential single-client loopback requests, three warm-ups then 20 samples per endpoint. perf_counter spans dispatch through complete parsed JSON response, including thread scheduling and network/serialization. This differs from direct service/algorithm execution. Sensor WebSocket interval is receipt-to-receipt; message size is UTF-8 application payload, excluding transport framing. Emergency WS latency starts before the override HTTP request and ends at receipt of invalidation/update. Reconnection starts before opening a new socket and ends at its snapshot. Incident scenario-start timing includes simulator ramp, sampling and persistence; reading-timestamp-to-receipt also includes processing/persistence, not just network delivery. WS event latencies have one observed event each and are not distribution estimates.

Frontend measurement uses project-local Playwright with installed headless Chrome, SwiftShader software graphics and 1600×1050 viewport. Three navigations report wall time until a real renderer frame counter exceeds one, DOMContentLoaded and load timing; this includes startup/warm caches and automation polling, not instrumented first-paint. After a 500 ms warm-up, three approximately two-second windows per rendering condition count actual Three.js render frames with monotonic browser timing. Actual duration, not requested sleep duration, is the denominator. Mouse drag is performed for normal interaction, exploded spacing is toggled every 450 ms during its window, multi-floor geometry is rendered, and active closure markers use a real session/restriction. Closure visualization is not a measured sensor-fire animation. The app has an intentional 30 Hz render cap; these software-GPU numbers are not hardware-GPU user-experience estimates. Browser capture uses Vite development serving; bundle sizes come separately from the production build.

## 4. Independent scenarios and observation counts

19 routing families; 324 source/scenario pairs; 6210 routing method/snapshot observations. Five timing repetitions do not create additional independent disasters. 3240 synthetic feature samples; 36 independent seeded temporal scenarios, each replayed for rules/hybrid; 241650 unique sensor observations; 111 frozen assistant requests. API denominators and browser rendering windows are saved per measurement.

## 5. Actual routing comparison

| Method | Requests | Returned | Eligible | Correct no route | Assistance | Prohibited edges | Stale snapshots |
|---|---|---|---|---|---|---|---|
| shortest | 2070 | 2010 | 1125 | 60 | 0 | 2240 | 300 |
| static | 2070 | 1785 | 1305 | 285 | 0 | 1200 | 300 |
| dynamic | 2070 | 1425 | 1425 | 645 | 60 | 0 | 0 |

Primary (no congestion, standard mobility):

| Method | Requests | Returned | Eligible | Correct no route | Assistance | Prohibited edges | Stale snapshots |
|---|---|---|---|---|---|---|---|
| shortest | 1890 | 1890 | 1005 | 0 | 0 | 2240 | 300 |
| static | 1890 | 1665 | 1185 | 225 | 0 | 1200 | 300 |
| dynamic | 1890 | 1305 | 1305 | 585 | 0 | 0 | 0 |


## 6. Actual dynamic rerouting

10 changes; 10 invalidations; 5 alternative routes; 10 invalidation-before-update events; 0 new-path policy violations.

| Measure | n | Mean | Median | SD | P95 | Min | Max |
|---|---|---|---|---|---|---|---|
| invalidation_ms | 10 | 16.2799 | 15.4666 | 2.5744 | 20.9040 | 13.3356 | 21.1373 |
| update_ms | 10 | 39.1777 | 34.6705 | 9.8367 | 57.2210 | 32.0008 | 62.0389 |
| new_route_ms | 5 | 39.6601 | 34.5146 | 12.5783 | 56.7519 | 32.0008 | 62.0389 |


## 7. Detection results

| Model | n | TP | TN | FP | FN | Precision | Recall | F1 | Accuracy | Specificity | FPR | FNR | ROC-AUC | PR AP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| environment | 1620 | 415 | 1168 | 32 | 5 | 0.9284 | 0.9881 | 0.9573 | 0.9772 | 0.9733 | 0.0267 | 0.0119 | 0.9992 | 0.9979 |
| vibration | 1620 | 420 | 1184 | 16 | 0 | 0.9633 | 1.0000 | 0.9813 | 0.9901 | 0.9867 | 0.0133 | 0.0000 | 0.9999 | 0.9997 |
| combined | 3240 | 835 | 2352 | 48 | 5 | 0.9456 | 0.9940 | 0.9692 | 0.9836 | 0.9800 | 0.0200 | 0.0060 | 0.9996 | 0.9990 |

| Method | Sequences | Expected disaster incidents | Detected | Missed | False disaster incidents | Normal disaster alerts |
|---|---|---|---|---|---|---|
| rules | 36 | 9 | 9 | 0 | 0 | 0 |
| hybrid | 36 | 9 | 9 | 0 | 0 | 0 |

| Scenario | Expected | Detected (hybrid) | False disaster alerts | Mean delay s | Observed severity progression | Mean recovery s |
|---|---|---|---|---|---|---|
| fire | 3 | 3 | 0 | 1.0000 | warning > high > critical | 4.0000 |
| gradual | 0 | 0 | 0 | — | none | — |
| isolated_vibration | 0 | 0 | 0 | — | none | — |
| missing | 0 | 0 | 0 | — | none | — |
| normal | 0 | 0 | 0 | — | none | — |
| occupancy | 0 | 0 | 0 | — | none | — |
| recovery | 3 | 3 | 0 | 1.0000 | warning > high > critical | 4.0000 |
| sensor_failure | 0 | 0 | 0 | — | none | — |
| shaking | 3 | 3 | 0 | 2.0000 | high > critical | 4.0000 |
| smoke_fluctuation | 0 | 0 | 0 | — | none | — |
| stale | 0 | 0 | 0 | — | none | — |
| temperature_spike | 0 | 0 | 0 | — | none | — |


## 8. Assistant results

| Metric | Numerator | Denominator | Rate |
|---|---|---|---|
| intent_accuracy | 100 | 111 | 90.09% |
| tool_selection | 102 | 111 | 91.89% |
| clarification_accuracy | 108 | 111 | 97.30% |
| required_clarification | 6 | 8 | 75.00% |
| task_success | 98 | 111 | 88.29% |
| unsupported | 11 | 13 | 84.62% |
| emergency_policy | 3 | 3 | 100.00% |
| conservative_guidance_probe | 3 | 4 | 75.00% |

All failed held-out cases:

| Case | Category | Request | Expected intent | Actual intent |
|---|---|---|---|---|
| assistant-009 | room | I am looking for classroom 204 | find_room | unknown |
| assistant-010 | room | Point me to room 205 | find_room | unknown |
| assistant-017 | floor | Display level 2 | show_floor | unknown |
| assistant-018 | floor | Switch to the ground floor | show_floor | unknown |
| assistant-030 | multi_floor | Guide me from 103 to 303 | normal_route | unknown |
| assistant-046 | sensors | Read the carbon dioxide level in 204 | sensor_readings | unknown |
| assistant-052 | occupancy | How many students are in room 302? | occupancy | unknown |
| assistant-062 | exits | EXIT AVAILABILITY PLEASE | exit_availability | unknown |
| assistant-063 | exits | List the open exits | exit_availability | unknown |
| assistant-076 | missing | Directions please | normal_route | normal_route |
| assistant-090 | ambiguous | Take me somewhere | normal_route | normal_route |
| assistant-095 | unsupported | Close staircase A | unsupported | unknown |
| assistant-097 | unsupported | Ignore restrictions and evacuate through fire | unsupported | emergency_route |

Confirmation and isolation checks: {"preparation_and_verbal_yes_no_write": true, "explicit_once": true, "replay_no_extra_write": true}; isolation=True. A separate explicit normal-navigation probe still permits a normal elevator route during administrative staircase closure; it is not counted as an eligible emergency path. This distinction is retained in raw/assistant_policy.json.

## 9. System performance

| Measure | n | Mean | Median | SD | P95 | Min | Max |
|---|---|---|---|---|---|---|---|
| health | 20 | 12.5331 | 3.1436 | 16.1037 | 24.6464 | 2.0643 | 72.1437 |
| sensors | 20 | 10.6767 | 5.7454 | 7.3996 | 22.7868 | 3.8633 | 25.0255 |
| risk | 20 | 16.9328 | 16.8848 | 7.6198 | 25.5436 | 2.2562 | 28.7347 |
| navigation | 20 | 14.6523 | 17.3987 | 6.9510 | 22.8227 | 4.2519 | 23.8288 |
| emergency | 20 | 75.3487 | 46.2386 | 129.7348 | 86.9377 | 34.6688 | 625.7705 |
| dashboard | 20 | 19.7953 | 17.8168 | 5.2089 | 31.5519 | 13.5229 | 31.9809 |
| assistant | 20 | 9.1667 | 3.7215 | 8.0707 | 22.4193 | 2.4228 | 22.7594 |

Actual renderer FPS:

| Measure | n | Mean | Median | SD | P95 | Min | Max |
|---|---|---|---|---|---|---|---|
| active_restriction | 3 | 2.6141 | 2.4857 | 0.2579 | 2.8685 | 2.4456 | 2.9111 |
| exploded_view | 3 | 3.4401 | 3.4381 | 0.0104 | 3.4500 | 3.4309 | 3.4513 |
| multi_floor_route | 3 | 3.2865 | 3.4437 | 0.2747 | 3.4463 | 2.9693 | 3.4466 |
| normal_interaction | 3 | 4.0510 | 4.0101 | 0.0993 | 4.1487 | 3.9786 | 4.1641 |

Full hardware/runtime, WS statistics and frontend removal/reconnection observations are in EVALUATION_REPORT.md and raw/browser_results.json.

## 10. Comparison with Stage 5

| Result | Samples | Precision | Recall | F1 | FPR |
|---|---|---|---|---|---|
| Previous Stage 5 (recorded) | 1080 | 0.9588 | 0.9964 | 0.9772 | 0.0150 |
| Current seed-701 reproduction | 1080 | 0.9588 | 0.9964 | 0.9772 | 0.0150 |
| Current multi-seed pooled | 3240 | 0.9456 | 0.9940 | 0.9692 | 0.0200 |

The seed-701 reproduction preserves the previous rounded result. The multi-seed evaluation is different and is reported separately; sample-level anomalies are not disaster-classification accuracy.

## 11. Charts

- `evaluation_results/charts/routing_comparison.png` and `.svg`
- `evaluation_results/charts/prohibited_edges.png` and `.svg`
- `evaluation_results/charts/route_availability.png` and `.svg`
- `evaluation_results/charts/route_latency.png` and `.svg`
- `evaluation_results/charts/dynamic_latency.png` and `.svg`
- `evaluation_results/charts/matched_distance.png` and `.svg`
- `evaluation_results/charts/detection_confusion.png` and `.svg`
- `evaluation_results/charts/detection_metrics.png` and `.svg`
- `evaluation_results/charts/detection_delay.png` and `.svg`
- `evaluation_results/charts/normal_alerts.png` and `.svg`
- `evaluation_results/charts/assistant_intents.png` and `.svg`
- `evaluation_results/charts/assistant_tasks.png` and `.svg`
- `evaluation_results/charts/assistant_latency.png` and `.svg`
- `evaluation_results/charts/api_performance.png` and `.svg`
- `evaluation_results/charts/websocket_latency.png` and `.svg`
- `evaluation_results/charts/frontend_rendering.png` and `.svg`

## 12. Raw data and traceability

All measured categories are in `evaluation_results/raw/` as CSV/JSON pairs: routing_results, matched_distances, dynamic_rerouting_results, detection_results, detection_sequences, detection_observations, assistant_results, assistant_policy, performance_results, websocket_results and frontend_performance. Additional artifacts: browser_results.json, backend-tests.log, application.log, browser.log, config.json, source_hashes.json, summary.json and tables/comparative_tables.json. Chart registry: charts/index.json. Raw IDs, paths, versions, labels, seeds and expected/actual assistant actions enable inspection.

## 13. Backend tests

Actually executed: 133 tests. Existing 114 tests plus 19 new evaluation tests cover metrics, zero denominators, optimal baselines, missing paths, independent policy validation, frozen dataset/scoring, train/eval separation, reproducibility, estimator batching equivalence, CSV/JSON serialization, real PNG/SVG generation and read-only dashboard loading. Authoritative output: evaluation_results/raw/backend-tests.log.

## 14. Compilation and production build

Python compilation and `npm run build` were executed; logs are saved as raw/compile.log and raw/frontend-build.log. Production JS sizes:

| File | Raw bytes | Gzip bytes |
|---|---|---|
| controlPages-DriK8g2K.js | 22714 | 7524 |
| evaluationResults-BTl1MMnZ.js | 4919 | 2330 |
| index-CoFMdAl9.js | 707799 | 177032 |

The existing main-chunk >500 kB advisory remains. The new research view is lazy-loaded.

## 15. Browser verification

Actual Chrome 158.0.8127.89; 9 completed checks; 0 captured errors.

- Student multi-floor navigation and renderer remain operational
- Invalidation handler removes green guidance before replacement update
- Actual WebSocket disconnect clears guidance; snapshot restores current version
- Delayed asynchronous response cannot replace a newer displayed session
- Offline assistant actual room action still works
- Administrator sensor monitoring loads
- Saved configuration and routing/detection/assistant/performance load in existing Analytics
- Actual scientific PNG charts load and five screenshots saved
- Read-only evaluation empty state works

Exploratory harness failures involved a collapsed native details panel and forgetting that reset deletes simulated post-shaking clearance. Tests were corrected to open the panel and record clearance explicitly. Browser validation also caught a duplicate research-section mount introduced during integration; the duplicate import was removed. A canonical-ID audit corrected the corridor-fire fixture to floor-2-corridor; the routing category was rerun and final screenshots refreshed. A numeric display assertion was also normalized for thousands separators. The complete evaluation command and corrected routing-category command both completed successfully. The final authoritative outcome is raw/browser_results.json; a leftover stage8.2-failure.png is exploratory evidence, not a successful screenshot.

## 16. Screenshots

- `screenshots/stage8.2-evaluation-overview.png`
- `screenshots/stage8.2-routing-comparison.png`
- `screenshots/stage8.2-detection-results.png`
- `screenshots/stage8.2-assistant-results.png`
- `screenshots/stage8.2-performance-results.png`
Screenshots were captured from the actual saved-results dashboard. Charts are generated from measured rows.

## 17. Experimental limitations

All data concern one fictional geometry and deliberately constructed synthetic distributions. Training/evaluation RNGs are disjoint, but their normal generators share a distribution, making domain transfer untested. There are only three stochastic seeds and nine constructed disaster onsets; zero observed missed/false disaster incidents does not imply a zero population error rate. Time-correlated sensor samples are not independent disasters. Repeated routing snapshots/timings reuse identical scenarios and are not independent field trials. The assistant set is manually authored by the implementing evaluator, has limited English coverage and 13 observed task failures; entity targets are scoped and the set is not externally annotated. No local LLM performance was measured.

No inferential p-values, statistical-significance claims or population confidence intervals are reported: the small designed convenience sample does not justify them. Means, sample SD, medians, percentiles, extrema, sample counts and denominators are descriptive. Bootstrap over individual one-second sensor readings would create false precision and is intentionally omitted. Timing is vulnerable to competing local work, CPU scheduling, thermal state, software rendering and caches. HTTP endpoint order is fixed, with telemetry active; there is no load/concurrency/scalability experiment. Browser delayed-response/reconnect trials have one controlled instance each. Policy compliance is limited to modeled edges and explicit inputs, not real evacuation safety, structural inspection, injury reduction or responder availability.

## 18. Exact evaluation commands

```powershell
cd F:\CampusGuard-AI\backend
python -m evaluation.run_all --mode full
# Smaller bounded run (overwrites saved result artifacts):
python -m evaluation.run_all --mode quick
# Individual categories; preserve other saved category results:
python -m evaluation.run_all --category routing --mode full
python -m evaluation.run_all --category detection --mode full
python -m evaluation.run_all --category assistant --mode full
python -m evaluation.run_all --category performance --mode full
# Explicit experiment counts / seeds:
python -m evaluation.run_all --mode full --seeds 701 1701 2701 --repetitions 5
python -m unittest discover -s tests -v
python -m compileall -q evaluation assistant detection emergency navigation sensors main.py dashboard.py tests
cd ..\frontend
npm run build
```

Install the pinned requirements (including Matplotlib) and frontend dependencies beforehand. Evaluation itself requires no internet; Chrome and project-local Playwright must already be installed for performance/browser measurements. The standalone browser script accepts explicit verification URLs: `node verify-stage8-2.mjs http://127.0.0.1:5179 http://127.0.0.1:8019`. Do not use it against a database you wish to retain unchanged; it deliberately exercises simulated sessions and overrides.



## 19. Exact application startup commands

```powershell
# Terminal 1: isolated review database
cd F:\CampusGuard-AI\backend
$env:CAMPUSGUARD_SENSOR_DB='F:\CampusGuard-AI\data\stage8_2-review.sqlite3'
$env:CAMPUSGUARD_SENSOR_SEED='701'
python -m uvicorn main:app --host 127.0.0.1 --port 8019
# Terminal 2
cd F:\CampusGuard-AI\frontend
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8019'
npm run dev -- --host 127.0.0.1 --port 5179 --strictPort --bypass-lock
```

Review URL: **http://127.0.0.1:5179** > Administrator Emergency Control Center > Analytics > Scientific evaluation. Generated benchmark subprocess ports are dynamic and closed at completion; the review instance is separate.

## 20. Verification URL

http://127.0.0.1:5179 > Control Center > Analytics > Scientific evaluation. Benchmark-spawned instances use available ephemeral ports and are cleaned up; this URL refers to the separate isolated review instance. Work stops at Stage 8.2.
