# Preserved synthetic scientific evaluation

The original Stage 8.2 configuration 8.2.1 results are retained, not rerun or updated to imply a new experiment. The full [evaluation report](../EVALUATION_REPORT.md), [summary JSON](../evaluation_results/summary.json) and [72-file SHA-256 manifest](evidence/scientific-artifact-hashes.json) are the sources of truth.

Research questions concern modeled route-policy compliance, route invalidation/recovery, synthetic anomaly evidence, incident persistence, deterministic assistant limitations and local computation cost. Seeds 701/1701/2701, five repetitions, frozen 111-request assistant data, 19 routing scenario families and explicitly isolated fixtures are documented in the original report. Baselines are distance-only shortest, initial static hazard-aware and refreshed dynamic hazard-aware routes. Returned availability must be distinguished from policy eligibility.

| Method | Requests | Returned | Eligible | Correct no route | Prohibited edge traversals | Stale snapshots |
|---|---:|---:|---:|---:|---:|---:|
| shortest | 2070 | 2010 | 1125 | 60 | 2240 | 300 |
| static | 2070 | 1785 | 1305 | 285 | 1200 | 300 |
| dynamic | 2070 | 1425 | 1425 | 645 | 0 | 0 |

The dynamic method's lower availability includes correct no-route decisions; more returned paths do not imply safer guidance. Traversals and repeated snapshots are not independent incident counts.

![Routing comparison](../evaluation_results/charts/routing_comparison.png)
![Detection metrics](../evaluation_results/charts/detection_metrics.png)
![Dynamic latency](../evaluation_results/charts/dynamic_latency.png)
![Assistant tasks](../evaluation_results/charts/assistant_tasks.png)

Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2PR/(P+R), false-positive rate = FP/(FP+TN). Interpret these within each annotated synthetic outlier task. Isolation Forest scores are not disaster-class probabilities. The full report separates feature outliers from rule/hybrid incident sequences, retains failures and defines each timing boundary.

Original dynamic-session measurements contain ten invalidations and five alternative routes; the other updates correctly remove availability. Mean service update time is 39.1777 ms over ten observations, including synchronous processing and SQLite persistence, not browser/network end-to-end latency. Assistant exact task success checks intent, annotated slots, tool/actions and actual data, rather than plausible text. Software-GPU browser results are not hardware-GPU estimates.

## Reproducibility without overwriting evidence

Verify preserved hashes with `python scripts/verify_repository.py`. To rerun experiments, use a separate disposable checkout. From its `backend` directory run `python -m evaluation.run_all --help`, then `python -m evaluation.run_all --mode full`. The existing runner writes to that checkout?s `evaluation_results` and regenerates its reports; it has no output-directory CLI flag. Preserve the original workspace and its evidence; do not commit regenerated results as the original experiment. The original config, source hashes, raw data and charts remain unchanged. Current source restoration verification is separate from the historical scientific experiment.

No synthetic result estimates real-world disaster accuracy, certified evacuation safety, independent accessibility, population impact or deployment scalability. See the original report for exact dataset construction, per-stratum results, assistant errors, latency definitions and limitations.
