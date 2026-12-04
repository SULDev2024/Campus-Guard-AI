# Pitch content — 12 slides

Content only; no PowerPoint created. Keep synthetic and local-only labels visible.

## 1. CampusGuard AI

Evidence-aware campus navigation and safety simulation. Offline hackathon MVP.

Visual: `submission/screenshots/student-desktop.png`.

Speaking notes: “We connect a shared building model with current simulated evidence and explicit routing limits.”

Evidence: `PROJECT_DESCRIPTION.md`.

## 2. The campus problem

Indoor routes and hazard information can be fragmented. Accessibility needs explicit handling.

Visual: `submission/screenshots/digital-twin.png`.

Speaking notes: “We are demonstrating the workflow, not claiming field emergency effectiveness.”

Evidence: `SYSTEM_ARCHITECTURE.md`.

## 3. One connected solution

Student Navigation and Control Center share geometry, telemetry and routing services.

Visual: `submission/screenshots/control-center.png`.

Speaking notes: “Both interfaces use the same state and one renderer.”

Evidence: `SYSTEM_ARCHITECTURE.md`.

## 4. Main innovation

Versioned guidance links evidence to permitted graph connections. No-route is a valid outcome.

Visual: `submission/screenshots/dynamic-rerouting.png`.

Speaking notes: “The contribution is traceable integration rather than a new shortest-path algorithm.”

Evidence: `backend/emergency/service.py`.

## 5. System architecture

Three.js + REST/WebSockets + FastAPI + NetworkX + SQLite. Deterministic assistant tools.

Visual: `SYSTEM_ARCHITECTURE.md (complete-system Mermaid diagram)`.

Speaking notes: “There is no required cloud service or paid model.”

Evidence: `SYSTEM_ARCHITECTURE.md`.

## 6. Digital twin and virtual IoT

Three floors, eighteen classrooms, ninety simulated sensors. Normal multi-floor directions.

Visual: `submission/screenshots/sensor-monitoring.png`.

Speaking notes: “Locations are selected manually; we do not track occupants.”

Evidence: `frontend/src/data/building.json`.

## 7. Detection evidence

Synthetic outlier P/R/F1: 0.9456 / 0.9940 / 0.9692. Incident experiment: rules and hybrid both 9/9.

Visual: `submission/charts/detection_metrics.png`.

Speaking notes: “These are different tasks. Forty-eight false positives and five misses remain in the outlier data.”

Evidence: `evaluation_results/raw/detection_results.json`.

## 8. Dynamic emergency evacuation

Shortest/static/dynamic prohibited traversals: 2240 / 1200 / 0. Ten ordered invalidations; five alternatives.

Visual: `submission/charts/prohibited_edges.png`.

Speaking notes: “These are repeated modeled snapshots, not real evacuations. We withhold unavailable paths.”

Evidence: `evaluation_results/raw/routing_results.csv`.

## 9. Accessibility and inclusion

Normal step-free preferences. Upper-floor emergency limitation → local assistance request.

Visual: `submission/screenshots/assistance-center.png`.

Speaking notes: “No verified upper-floor step-free path exists in this model. No responder is contacted.”

Evidence: `backend/emergency/accessibility.py`.

## 10. Scientific evaluation and failures

111 assistant cases: 100 intent, 98 exact tasks. 133 backend tests. Software rendering remains slow.

Visual: `submission/charts/assistant_tasks.png`.

Speaking notes: “All thirteen task failures are available. The measured limits are part of the result.”

Evidence: `FINAL_HACKATHON_RESULTS.md`.

## 11. Practical implementation and future

Reproducible offline startup and curated evidence. Next: surveyed maps, real sensors, auth and independent field evaluation.

Visual: `submission/charts/rendering-comparison.png`.

Speaking notes: “The default demo needs no paid API. Production security and physical validation remain future work.”

Evidence: `STAGE8_4_REPORT.md`.

## 12. Conclusion

A working, testable campus simulation linking evidence, routes and accessible failure states.

Visual: `submission/screenshots/no-route.png`.

Speaking notes: “We can explain why guidance changes, show the evidence and state when the model cannot offer a path.”

Evidence: `DEMO_SCRIPT.md`.
