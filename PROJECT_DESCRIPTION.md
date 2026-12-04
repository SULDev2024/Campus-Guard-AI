# CampusGuard AI project description

## Approximately 50 words

CampusGuard AI is an offline university safety and navigation prototype. An interactive three-floor digital twin combines simulated IoT readings, anomaly detection, incident monitoring and hazard-aware evacuation routing. Students receive modeled directions and accessibility assistance options; administrators inspect live evidence. Reproducible synthetic experiments expose performance, policy compliance and current limitations.

## Approximately 150 words

CampusGuard AI helps demonstrate how a university could connect indoor navigation with timely hazard information. Students and administrators use a shared interactive Three.js model of a fictional three-floor building. Ninety virtual sensors generate temperature, smoke, vibration, air-quality and occupancy readings. A FastAPI backend combines persistent rules with Isolation Forest outlier detection, maintains incidents and computes NetworkX routes.

Normal navigation supports floor transitions and accessibility preferences. Emergency navigation excludes prohibited connections and ordinary elevators, invalidates outdated guidance and returns an explicit no-route state when necessary. Upper-floor step-free limitations lead to a clearly labeled local assistance request rather than an invented accessible exit. A deterministic offline assistant executes bounded application tools.

Reproducible evaluations compare routing policies, synthetic detection, assistant tasks and measured system performance. All failed language cases and experimental limitations are retained. This hackathon MVP uses simulated sensors and local assistance; it is not certified emergency guidance, deployed authentication or actual emergency-service integration.

## Approximately 300 words

CampusGuard AI is a university navigation and safety demonstration that connects an interactive building model with simulated sensor evidence and explainable routing decisions. Its target users are students looking for rooms or accessible routes and campus operators inspecting incidents, telemetry and assistance requests.

Static directions can become unsuitable when modeled connections close. Separate navigation, sensor and management screens can also make it difficult to understand which evidence caused a route change. CampusGuard AI addresses this demonstration problem through one shared Three.js digital twin of a fictional three-floor building with eighteen classrooms. Ninety virtual sensors produce temperature, smoke, vibration, air-quality and occupancy readings. FastAPI coordinates live WebSocket updates, SQLite persistence, rule-based incident detection and separate Isolation Forest anomaly models.

NetworkX routing derives its graph from the same building coordinates used by the visualization. Normal navigation supports stairs, elevators and step-free preferences. Emergency routing filters prohibited edges and ordinary elevators, incorporates explicitly modeled costs, and invalidates guidance before presenting an alternative. If no eligible path remains, it clears the green route and reports unavailability. Because the model has no verified upper-floor step-free emergency connection, accessibility requests lead to local simulated assistance rather than fabricated refuge locations.

A deterministic offline campus assistant calls validated application tools to find rooms, calculate routes and inspect current information. Explicit confirmation is required before assistant-created assistance or evacuation sessions are stored. Administrator pages provide incident management, sensor history, evacuation monitoring, an event timeline and guided simulations.

Scientific evaluation includes controlled routing comparisons, synthetic sample and incident detection, a frozen English assistant dataset and single-machine performance measurements. Failures and slow software rendering are reported openly. The technical contribution is the integration of evidence, graph policy, versioned visualization and accessible failure states in a reproducible prototype. Future implementation requires surveyed geometry, physical sensor validation, institutional response procedures, production security and larger independent evaluations. No real-world emergency safety certification or responder integration is claimed.

## Product reference

Problem: connect indoor wayfinding with changing evidence. Solution: shared geometry, live incident/risk state and versioned hazard-aware routes. Users: students, visitors and campus operators. Stack: vanilla JavaScript, Vite, Three.js, Python 3.12, FastAPI, NetworkX, NumPy, scikit-learn and SQLite. Innovation: integrated stateful workflow and traceable evaluation, not a new graph algorithm. Accessibility: normal step-free options and explicit emergency limitations. Campus contribution: a testable communication/rehearsal prototype. Evidence: FINAL_HACKATHON_RESULTS.md. Limits: synthetic sensors/building, bounded English, software-GPU performance, local assistance and no production auth. Future: surveyed multi-building maps, validated devices, positioning, authenticated roles, institutional procedures, field trials and load testing.
