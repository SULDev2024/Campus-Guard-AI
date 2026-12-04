# Stage 8.4 final release report — completion 8.4.1

## Executive summary and final project status

Remaining release preparation completed on 3 December 2026. Acceptance requires the accompanying integrity check to show zero errors. No redesign or major feature was introduced. Existing documentation, real screenshots, measured charts and actual API examples were reused.

## Completed functionality and release preparation

Fresh checks exercise Student Navigation, three-floor digital twin, normal multi-floor routes, offline campus assistant, Control Center, live sensors, sensor-based simulated fire detection, emergency routing, automatic rerouting, no-route behavior, local accessibility assistance, scientific evaluation and reset.

Fixed a genuine startup defect in scripts/demo_common.ps1: stale, exited or inaccessible process records without a readable StartTime return false rather than crashing ownership checks. Shutdown still requires matching PID and creation time.

## Fresh backend, compilation and production build

133 backend tests passed in 9.533 seconds. Python compilation exit 0. Sources: data/stage8_4_1/backend-tests.log, backend-status.json and compile.log. The first invocation from project root failed eight imports; the complete rerun from backend passed. Tests require that working directory.

Production build passed through startup: 41 modules; existing >500 kB chunk advisory remains. See frontend-build.log and build-assets.json for fresh emitted sizes. No warning threshold was raised.

## Fresh browser and demonstration verification

Browser: 14 check groups, zero reported errors, including desktop/mobile, actual interaction, routing, telemetry and reconnection. Full continuous 18-step rehearsal: 10 grouped checks, zero errors. Actual fire detection, route-version invalidation/alternate stair, both-stair no-route and assistance were observed, not fabricated. Sources: data/stage8_4_1/browser-results.json and rehearsal-results.json; actual responses in submission/api-examples/live-rehearsal.json.

Startup lifecycle passed duplicate-start refusal, occupied-port refusal without disturbing unrelated listener, tracked shutdown including worker, old database retention and restart from another directory into a fresh normal database. Sources: lifecycle-results.json, lifecycle.log, health.log and shutdown.log. Initial stale-process startup failure was fixed before successful lifecycle verification.

Fresh evidence is copied into submission/reports/fresh/. Prior data/stage8_4 checks are separately copied into reports/historical/. Not every historical supplementary assistant confirmation/isolation test was independently rerun in this completion stage.

## Scientific artifact preservation

Fresh audit verified all 72 original artifacts against the existing Stage 8.3 SHA-256 baseline: zero mismatches. CSV and JSON row values agree. No original experiment was regenerated. Sources: fresh/evidence-audit.json and reports/scientific-artifact-hashes.json.

## Verified scientific findings

Historical synthetic routing: 2070 requests per method; dynamic returns 1425 eligible routes and correctly withholds 645 with zero prohibited-edge traversals; shortest has 2240 and static 1200 prohibited traversals. Sample anomaly classification: 835 TP, 2352 TN, 48 FP and 5 FN; precision 0.9456, recall 0.9940, F1 0.9692. This differs from incident detection: nine designed incident onsets detected for each rules/hybrid evaluation. Assistant: 100/111 correct intents, 98/111 exact tasks; all 13 failures retained. Sources: EVALUATION_REPORT.md, FINAL_HACKATHON_RESULTS.md, evaluation_results/raw and summary.json in source archive.

## Performance measurements and boundaries

No new FPS, page-load or API latency benchmark was collected in 8.4.1. Historical Stage 8.4 software-renderer verification: normal 9.54 FPS, multi-floor 7.24 FPS, wall-to-render 2487 ms (three loads), normal HTTP 24.14 ms and emergency HTTP 77.61 ms (20 sequential samples each), five sensor intervals averaging 1427.15 ms. Source: reports/historical/final-performance-summary.json. Historical Stage 8.3 software-GPU improvement 4.40 to 9.59 FPS and JS increase 735432 to 764318 bytes are not hidden. Fresh build-assets.json records current bundle sizes, not a new rendering benchmark.

## Security review

Existing SECURITY_REVIEW.md records typed validation, fixed assistant tools, confirmations, scoped contexts and parameterized SQLite. Authentication/authorization remain absent. Final package integrity uses explicit source selection, forbidden-file checks and high-confidence secret/private-key pattern scanning, including source ZIP content. This is not a professional audit, vulnerability certification or proof of absence of all secrets. No external submission occurred.

## Startup, shutdown, reset and URL

```powershell
cd F:\CampusGuard-AI
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
# After the demonstration:
.\scripts\stop_demo.ps1
```

URL: **http://127.0.0.1:5182**. Exact manual fallback: DEMO_SCRIPT.md. Reset simulation/overrides, end sessions and resolve assistance; stop/start creates a fresh isolated database while retaining old history. Reload the browser after restart.

## Generated documentation and submission structure

Root README.md updated; STAGE8_4_REPORT.md and SOURCE_SUBMISSION_GUIDE.md created. Existing project description, architecture, final results, pitch, demo script, Q&A and security documentation copied into submission/.

submission/README.md indexes all documents. reports/ contains stage, evaluation, performance and security reports plus fresh/ and historical/ evidence. screenshots/INDEX.md indexes actual application PNGs. charts/INDEX.md indexes measured PNG/SVG pairs. api-examples/ contains actual responses. source-code.zip includes clean source and original scientific artifacts. source-manifest.json and package-manifest.json inventory files/hashes. Final wrapper: CampusGuard-AI-Hackathon-Submission.zip. No PowerPoint or video was created.

## Remaining limitations

All sensors are simulated; the building is fictional; evaluation uses synthetic scenarios. Real-world emergency safety is unestablished. Production authentication and authorization and real emergency-service integration are absent. Location is manually selected. Upper-floor accessible evacuation paths are not independently validated. Optional live Ollama integration was not exercised. Historical software-GPU rendering improved from 4.40 to 9.59 FPS; Stage 8.3 JavaScript increased from 735432 to 764318 bytes (+28886; 3.93%). No certification or hardware-GPU claim is made.

## Release acceptance checklist

- [x] Final report, submission README and required document copies exist.
- [x] Reports populated; root README contains startup/shutdown/health/reset guidance and manual fallback link.
- [x] Fresh backend, compilation, build, lifecycle, critical browser and complete demo checks executed successfully.
- [x] All 72 scientific artifacts unchanged.
- [x] Package integrity, relative links, images, JSON, manifests and archive CRC checked; consult submission/integrity-check.json and data/stage8_4_1/package-result.json.
- [x] Historical measurements and limitations disclosed.

No remaining execution blocker observed. This does not establish real-world emergency suitability.
