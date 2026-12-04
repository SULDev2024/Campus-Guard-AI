# Final hackathon results — verified evidence

Stage 8.4 cross-checks the preserved Stage 8.2 CSV/JSON against the saved summaries; it does not rerun or overwrite those experiments. `data/stage8_4/evidence-audit.json` records row/value checks and recomputed routing, confusion, assistant and incident counts. All 72 original artifacts have unchanged SHA-256 hashes. Historical Stage 5 values are not used as current headline results.

## Compact evidence table

| Metric | Baseline | CampusGuard AI | Interpretation | Limitation | Supporting source |
|---|---|---|---|---|---|
| Prohibited traversals | shortest 2240; static 1200 | dynamic 0 | Current restrictions enforced | Repeated fictional snapshots | evaluation_results/raw/routing_results.csv |
| Eligible route / all requests | shortest 1125/2070; static 1305/2070 | 1425/2070; 645 correct withheld | Explicit no-route can be correct | Returned ≠ eligible; includes accessibility strata | evaluation_results/raw/routing_results.json |
| Invalidation / replacement | retained baselines do not refresh | 16.28 ms mean invalidation n=10; 39.66 ms new path n=5 | 10/10 invalidation-before-update | Service + SQLite, not browser/network delay | evaluation_results/raw/dynamic_rerouting_results.csv |
| Synthetic anomaly precision / recall / F1 | No equivalent classifier baseline | 0.9456 / 0.9940 / 0.9692 | 835 TP, 2352 TN, 48 FP, 5 FN | 3240 constructed outlier vectors, not disasters | evaluation_results/raw/detection_results.csv |
| Synthetic anomaly FPR | — | 48/(2352+48) = 0.0200 | 2% sampled normal vectors flagged | Not real-world incident false-alarm rate | evaluation_results/raw/detection_results.json |
| Incident detection | rules 9/9 | hybrid 9/9; zero false disaster incidents | No hybrid incident-accuracy advantage shown | 36 sequences per method, nine designed onsets | evaluation_results/raw/detection_sequences.csv |
| Incident delay | rules fire 1 s; shaking 2 s | hybrid fire 1 s; shaking 2 s | Same synthetic incident delays | Patched one-second evaluation clock; live ramp differs | evaluation_results/raw/detection_sequences.json |
| Assistant intent / exact task | — | 100/111 (90.09%) / 98/111 (88.29%) | Bounded offline tool assistant | 13 failed tasks; manually authored English set | evaluation_results/raw/assistant_results.csv |
| Assistant service latency | — | mean 2.90 ms; P95 11.53 ms; n=111 | Direct service calls | Separate from HTTP/browser interaction | evaluation_results/raw/assistant_results.json |
| Historical HTTP emergency / assistant | — | 75.35 / 9.17 ms mean, n=20 each | Sequential loopback requests | No load/scalability estimate; emergency max625.77 ms | evaluation_results/raw/performance_results.csv |
| Stage 8.3 normal FPS | 4.4023 | 9.5859 | Delivered rendering changes | SwiftShader, n=3; no hardware GPU inference | data/stage8_3/comparison.json |
| Stage 8.3 total JS bytes | 735432 | 764318 | 28886 more bytes | Main engine >500 kB advisory remains | data/stage8_3/comparison.json |
| Final backend regression | 133 existing tests | 133 passed | Full suite rerun in project venv | Not a proof of all safety/security properties | data/stage8_4/backend-tests.log |

## Routing definitions and denominators

A is distance-optimal Dijkstra with ordinary elevators removed, the same mobility/source/exits, enabled/blocked flags honored, but no changing hazard evidence. B is the actual initial emergency policy retained as a static route. C is current EmergencyService routing. The primary hazard fixture disables occupancy congestion for controlled comparison; separately labeled congestion cases use the same modeled load for B/C. Accessibility cases share step-free policies. A/B retention is the experimental definition, not an inferior Dijkstra implementation.

There are 19 scenario families, 324 source/scenario pairs and 6210 method/snapshot records (2070 each). Repetitions are not independent disasters. Prohibited counts are edge traversals, not people or incidents. The independent policy oracle checks permitted connectivity, pauses, accessibility and hard exclusions. C has no false-unavailable outcome in these tested cases.

| Method | Requests | Returned | Eligible | Correct withheld | Prohibited traversals | Stale |
|---|---|---|---|---|---|---|
| Hazard-blind shortest | 2070 | 2010 | 1125 | 60 | 2240 | 300 |
| Static initial policy | 2070 | 1785 | 1305 | 285 | 1200 | 300 |
| Dynamic current policy | 2070 | 1425 | 1425 | 645 | 0 | 0 |

Matched eligible paths do not show an overall distance reduction: dynamic minus shortest mean +0.4804 m (n=1125), median 0; dynamic minus static +0.0004 m (n=1305), median 0, with rounding effects. Dynamic initial computation mean4.8465 ms versus shortest1.0381/static1.3354 ms; recalculation4.2873 ms (n=450). More computation buys current policy processing, not measured faster evacuation. Sources: `evaluation_results/raw/matched_distances.csv`, `routing_results.csv`, `summary.json`; full methodology `EVALUATION_REPORT.md`.

## Detection and assistant interpretation

Environmental model: 415TP/1168TN/32FP/5FN; vibration:420TP/1184TN/16FP/0FN. Pooled outlier classification is separate from incident creation. Training normal vectors and evaluation RNGs are disjoint but drawn from related synthetic distributions. Rules and hybrid replay the same 36 seeded temporal sequences; nine constructed fire/shaking/recovery onsets are detected by both. Zero observed false disaster incidents does not imply a zero population false-positive rate. Mean incident recovery is four synthetic seconds. Sources: `evaluation_results/raw/detection_results.json`, `detection_sequences.json`, `detection_observations.csv`.

Assistant failures are all thirteen IDs in `evaluation_results/raw/assistant_failures.json`: 009,010,017,018,030,046,052,062,063,076,090,095,097 (prefix assistant-). They include room/floor paraphrases, CO2/occupancy wording, ambiguity and unsupported-operation classification. The conservative guidance probe passed3/4: an explicit normal request could still use the ordinary elevator during stair closure; normal and emergency modes are separate. Three emergency-policy probes withheld unavailable evacuation guidance. Confirmation/isolation checks passed; this is not unrestricted language understanding or general authentication. No verified LLM/Ollama result exists. Source: `assistant_policy.json`, `assistant_results.json`, `EVALUATION_REPORT.md`.

## Rendering optimization and fresh release check

Historical Stage 8.3: (9.5859−4.4023)/4.4023×100 ≈117.75% mean normal FPS increase, using unrounded values in `comparison.json`; total JS increase (764318−735432)/735432×100 ≈3.93%. These are delivered application measurements with different materials/shadow quality/framing, not an isolated renderer experiment. The initial payload also rose707799→722813 bytes. The engine chunk remains595858 bytes and triggers the advisory. See PERFORMANCE_OPTIMIZATION_REPORT.md.

Fresh Stage 8.4 production verification: normal FPS 9.54, multi-floor 7.24; wall-to-render mean 2487.00 ms across three navigations; total JS 764318 bytes. Normal HTTP mean 24.14 ms and emergency HTTP mean 77.61 ms, 20 sequential calls each after three warm-ups. Sensor receipt interval mean 1427.15 ms over five intervals. These are a separate verification run, not a controlled new optimization comparison. Raw: `data/stage8_4/final-measurements.json`, `api-performance.json`, descriptive statistics `final-performance-summary.json`.

## Limitations and recommended visuals

One fictional building, three seeds, nine constructed disaster onsets, small designed convenience samples, manually authored English data, single-machine loopback, software GPU and evolving CPU/thermal/cache/telemetry state. No inferential significance, field safety, human evacuation-time benefit, hardware GPU performance or scale conclusion. Authentication, real positioning, physical sensors, actual responders and certified emergency deployment are absent. Slowness, failures and no-route outcomes are part of the evidence.

Use submission/charts/{routing_comparison,prohibited_edges,dynamic_latency,detection_confusion,detection_metrics,assistant_tasks,api_performance,rendering-comparison}.png. Each has an index with source, interpretation and limits. Show the actual no-route and assistance screenshots alongside successful routing. Sources use project-root-relative paths; source-code.zip includes all 72 frozen experimental files for offline inspection.
