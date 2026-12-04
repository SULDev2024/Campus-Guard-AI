# AI and algorithms

## Graph construction and normal routing

`backend/navigation/building_graph.py` derives classroom interiors/doors, corridor intersections, stair landings, elevator/restroom approaches and two ground-floor exits from the canonical building JSON. Edge attributes store geometry, physical distance, connection type, accessibility and availability. Current counts are 95 nodes and 98 undirected edges.

`navigation/router.py` copies eligible nodes and edges into a usable graph. NetworkX Dijkstra minimizes the sum of nonnegative edge weights. Shortest uses default cost; stairs removes elevator transitions; step-free removes every edge without step-free access. Elevator-preferred adds 12 equivalent cost units to stair transitions and multiplies elevator transition cost by 0.15. Optional risk weighting adds `max(0, risk_score) * risk_factor`; it is not a probability. Floor-view spacing changes rendering only.

```text
usable = filter(graph, enabled, blocked, preference)
path = dijkstra(usable, source, destination, weight)
return segments, floor_transitions, distances, estimated_time, instructions
```

Normal walking time assumes 1.25 m/s, stairs 0.72 m/s, elevator wait 12 s and elevator travel 4 s per floor. These are prototype assumptions. Unknown locations return 404; disconnected routes return 409.

## Dynamic emergency routing

`emergency/hazard_mapper.py` associates current evidence and overrides with edges. `graph_policy.py` removes blocked/disabled/unavailable edges, high/critical risk, ordinary elevator transitions when prohibited, and inaccessible transitions for step-free/assistance profiles. Remaining edge cost is physical distance plus warning/unknown risk penalties and a bounded occupancy-derived congestion penalty. Costs are modeled equivalent meters.

`emergency/router.py` calculates eligible exit routes. Active shaking and post-event assessment can pause guidance. `emergency/service.py` refreshes persistent sessions when relevant hazard state changes, invalidates old guidance, increments route versions and publishes replacement or no-route states. The frontend handles stale versions and reconnection. A path is never guaranteed. Upper-floor step-free requests retain an assistance limitation rather than receiving an invented ordinary-elevator escape.

## Hybrid detection

`detection/preprocessing.py` checks timestamps, status, missing values and validity, then calculates bounded rolling means and rates. Stale/offline/missing values are not imputed to zero. Locations with no usable evidence remain unknown.

`DetectionService._assess_sync` runs persistence/corroboration rules, then separately scores environmental and vibration Isolation Forest models. Environmental vectors include temperature, temperature rate, smoke, smoke rate, CO2 and rolling averages. Model-only environmental outliers are warnings, not proof of fire. Coordinated shaking requires sustained multi-sensor, multi-floor rule evidence. The risk engine aggregates evidence before the incident manager deduplicates, escalates and eventually recovers incidents. SQLite persistence and WebSocket publication follow; emergency refresh responds to relevant changed hazard signatures.

Isolation Forest learns synthetic normal patterns and flags outliers. Its usefulness here is complementary anomaly evidence with no cloud dependency; it is not validated disaster classification. If model loading/training fails, rules-only fallback remains available. Risk indexes and anomaly scores are uncalibrated. See configuration and rule modules for exact thresholds rather than treating them as physical safety standards.

## Deterministic campus assistant

`assistant/intents.py` recognizes supported intents; `entities.py` resolves canonical room/floor references and conversation context. Typed tool schemas constrain execution against existing services. Missing slots produce clarification. Persistent actions require expiring, mode-bound, single-use explicit confirmation; administrator mode is read-only. Conversations have bounded capacity and TTL. The default assistant is offline and deterministic. An optional provider exists, but live Ollama behavior was not validated and is not claimed here.

These established algorithms were selected for a small explicit graph, explainable rules, reproducible anomaly experiments and bounded tool execution. The contribution is their implemented integration, not invention of Dijkstra or Isolation Forest. [Workflow diagrams](ARCHITECTURE.md) and [synthetic evaluation](SCIENTIFIC_EVALUATION.md) provide evidence and limitations.
