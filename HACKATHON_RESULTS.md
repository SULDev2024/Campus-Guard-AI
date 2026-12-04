# CampusGuard AI: measured hackathon findings

- **Modeled routing compliance:** dynamic produced 1425/2070 eligible paths and 645 correct no-route/withheld decisions, with zero prohibited-edge traversals. Hazard-blind shortest: 2240 prohibited traversals; static retained: 1200. These are repeated graph snapshots, not real evacuations.

- **Changing hazards:** 10/10 actual session changes broadcast invalidation before update; 5 found alternatives, and the remaining changes withheld paths. Mean invalidation 16.28 ms; mean new-route broadcast 39.66 ms.

- **Synthetic outlier detection:** pooled precision 0.9456, recall 0.9940, F1 0.9692, FPR 0.0200, over 3240 constructed feature vectors. This is not disaster-classifier or real-world accuracy.

- **Incident detection:** hybrid detected 9/9 constructed disaster onsets, with 0 false disaster incidents in 36 sequences. Rules-only had the same disaster counts; no hybrid accuracy advantage was established.

- **Offline assistant:** intent 100/111 (90.09%); exact tool/action task success 98/111 (88.29%). All 13 failed task cases are retained. Mean direct-service response 2.90 ms; P95 11.53 ms.

- **Real application:** emergency HTTP mean 75.35 ms/P95 86.94 ms; assistant HTTP mean 9.17 ms/P95 22.42 ms, each n=20 sequential loopback requests. Single machine; no scalability claim.

- **Verification:** 133 backend tests; 9 browser checks, 0 captured errors. Real delayed-response and reconnect checks exercise current guidance. Software-GPU frame-rate results and failed language cases must accompany the pitch.

## Routing comparison

| Method | Requests | Returned | Eligible | Correct no route | Assistance | Prohibited edges | Stale snapshots |
|---|---|---|---|---|---|---|---|
| shortest | 2070 | 2010 | 1125 | 60 | 0 | 2240 | 300 |
| static | 2070 | 1785 | 1305 | 285 | 0 | 1200 | 300 |
| dynamic | 2070 | 1425 | 1425 | 645 | 60 | 0 | 0 |

## Recommended pitch charts

Use `prohibited_edges.png`, `dynamic_latency.png`, `detection_confusion.png`, `assistant_tasks.png`, `api_performance.png` and `frontend_rendering.png` from `evaluation_results/charts/`. Explain that the system removes a route when its modeled connections are closed; an explicit no-route result can be correct.

## Limitations for judges

All data concern one fictional geometry and deliberately constructed synthetic distributions. Training/evaluation RNGs are disjoint, but their normal generators share a distribution, making domain transfer untested. There are only three stochastic seeds and nine constructed disaster onsets; zero observed missed/false disaster incidents does not imply a zero population error rate. Time-correlated sensor samples are not independent disasters. Repeated routing snapshots/timings reuse identical scenarios and are not independent field trials. The assistant set is manually authored by the implementing evaluator, has limited English coverage and 13 observed task failures; entity targets are scoped and the set is not externally annotated. No local LLM performance was measured.

No inferential p-values, statistical-significance claims or population confidence intervals are reported: the small designed convenience sample does not justify them. Means, sample SD, medians, percentiles, extrema, sample counts and denominators are descriptive. Bootstrap over individual one-second sensor readings would create false precision and is intentionally omitted. Timing is vulnerable to competing local work, CPU scheduling, thermal state, software rendering and caches. HTTP endpoint order is fixed, with telemetry active; there is no load/concurrency/scalability experiment. Browser delayed-response/reconnect trials have one controlled instance each. Policy compliance is limited to modeled edges and explicit inputs, not real evacuation safety, structural inspection, injury reduction or responder availability.

Full methodology and all failures: [EVALUATION_REPORT.md](EVALUATION_REPORT.md). No percentage improvement is claimed; underlying counts and values are shown.
