# Judges’ questions and answers

Sources: SYSTEM_ARCHITECTURE.md, EVALUATION_REPORT.md, FINAL_HACKATHON_RESULTS.md and SECURITY_REVIEW.md.

## 1. Why is this needed?

It explores connecting indoor wayfinding, changing hazard evidence and operator visibility in one campus workflow. It does not establish field effectiveness.

## 2. What is innovative?

The integration of canonical geometry, sensor evidence, versioned emergency routes, explicit accessibility limits and reproducible evaluation. Dijkstra and Isolation Forest are established methods.

## 3. Why Three.js?

It supports interactive browser WebGL geometry, floor separation and graph-aligned route visualization in the existing JavaScript client.

## 4. Why FastAPI?

Typed Python request validation, REST/WebSockets and direct reuse of NetworkX and scikit-learn fit the prototype.

## 5. Why NetworkX?

It offers inspectable graph metadata and weighted shortest-path operations suited to this small fictional building. Scale has not been demonstrated.

## 6. How does Dijkstra work?

It expands the lowest known cumulative nonnegative cost until the destination is reached. Here emergency routing compares permitted paths to eligible exits.

## 7. How is hazard routing different?

It filters hard-prohibited edges and ordinary elevators, then weights remaining paths with modeled risk, unknown-data and congestion penalties.

## 8. How does automatic rerouting work?

Incident/override changes refresh active sessions; prohibited guidance is versioned and invalidated before replacement or no-route updates are broadcast.

## 9. What is Isolation Forest?

Random partition trees isolate unusual feature vectors in fewer splits. Its scores indicate outliers, not fire probability or structural safety.

## 10. Why combine rules and ML?

Rules encode persistence and corroboration; outlier models flag unusual environmental/vibration patterns. The evaluated rules and hybrid had equal disaster counts, so no hybrid accuracy gain is claimed.

## 11. How is simulated fire detected?

Actual generated temperature and smoke evidence feeds persistence/corroboration rules. Selecting a scenario does not directly create an incident.

## 12. What happens during shaking?

Coordinated multi-floor vibration pauses guidance. After recovery, explicit simulated clearance is required; this is not a structural inspection.

## 13. What if sensors fail?

Offline/stale/missing readings become quality warnings or unknown evidence rather than zero. Conservative graph policy can withhold guidance.

## 14. What if the internet disconnects?

The default local server, assets and deterministic assistant work without internet after installation. Loss of the local backend/WS connection clears current guidance and reconnects; distributed offline routing is not implemented.

## 15. How is accessibility handled?

Normal routing supports step-free paths. Upper-floor emergency step-free requests return assistance_required because the model lacks a verified connection/refuge.

## 16. Why exclude elevators in emergencies?

The MVP has no verified evacuation elevator policy/infrastructure, so ordinary elevators are excluded from emergency routes.

## 17. What if no route exists?

Green geometry is cleared and an explicit unavailable or assistance-required result is shown; normal shortest-path fallback is not used.

## 18. Does the assistant use an LLM?

The verified default is deterministic intent/entity parsing and typed tools. Optional Ollama live integration was not tested and is not a verified capability.

## 19. How does it execute actions?

A fixed backend tool registry calls existing services; the browser validates allowlisted visual actions. Persistent assistant writes require an expiring single-use confirmation token.

## 20. Are these actual sensors?

No. All 90 sensors and the building are simulated. Real hardware integration needs calibration, fault handling and field validation.

## 21. How were results obtained?

Stage 8.2 uses 19 routing families, 324 source/scenario pairs, three detection seeds, 36 temporal sequences and 111 frozen assistant requests. CSV/JSON and methodology are preserved.

## 22. What failed?

There were 48 false-positive and five false-negative sample outlier predictions, 13 failed assistant tasks, software-GPU frame rates below interactive targets and a larger JS payload after refinement.

## 23. Can it scale across a university?

That is untested. Multi-building data modeling, concurrency, authorization, telemetry throughput and hardware rendering need explicit scale experiments.

## 24. How could a university implement it?

Survey geometry and accessible connections, validate devices and rules, agree institutional procedures, add authenticated roles/TLS/monitoring, then conduct supervised usability and field trials.

## 25. What personal data is collected?

Demo locations are manually selected; telemetry is synthetic and there is no indoor tracking. Assistant text and optional assistance messages may contain user-entered information, so avoid personal data in demos.

## 26. Is it secure?

Stage 8.4 performs a basic source/package review, not a professional audit. Strict models, parameterized SQLite and allowlisted tools help, but public deployment is not appropriate as-is.

## 27. Does administrator login exist?

No. The mode switch is not authorization; existing management APIs lack production authentication/authorization.

## 28. What does it cost?

No paid API is required for the default local demo. Production costs depend on devices, surveyed maps, hosting, maintenance and staffing; no measured total-cost estimate is available.

## 29. What are the main limits?

One fictional geometry, synthetic distributions, bounded English, no positioning/real dispatch, no verified upper-floor accessible emergency path, limited sample sizes and slow software rendering.

## 30. What is next?

Independent datasets, surveyed buildings, validated sensors, authenticated deployments, field usability/accessibility studies and load testing—not unverified emergency deployment.

## 31. Does zero prohibited traversal mean safe evacuation?

No. It establishes modeled edge-policy compliance in the tested snapshots, not real-world safety or reduced injuries.

## 32. Is detection F1 disaster accuracy?

No. Pooled 0.9692 F1 concerns 3,240 synthetic outlier vectors. Incident evaluation separately detected nine constructed onsets; rules and hybrid tied.

## 33. How fast is it?

Historical Stage 8.2 emergency HTTP mean was 75.35 ms across 20 sequential loopback calls. Stage 8.3 normal software-GPU rendering was 9.59 FPS. Stage 8.4 reports a separate fresh verification; no 60 FPS or scale claim.

## 34. Can the assistant ignore restrictions?

It cannot modify hazard controls and uses the same emergency engine. Some held-out unsupported requests were misclassified, so failures are retained. Explicit normal navigation remains distinct from emergency guidance.

## 35. Are assistance requests dispatched?

No. They are local SQLite simulation records shown in the administrator interface. No responder or emergency service is contacted.

## 36. How do you reset reproducibly?

Stop only tracked demo processes and start again. A new GUID database is created while old history and all scientific results are retained.
