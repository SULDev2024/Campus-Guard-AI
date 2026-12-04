# CampusGuard Synthetic Anomaly Evaluation

```json
{
  "title": "CampusGuard synthetic anomaly evaluation",
  "modelVersion": "campusguard-iforest-v1",
  "seed": 701,
  "trainingObservationsPerModel": 2000,
  "evaluationObservations": 1080,
  "syntheticEvaluationMix": {
    "normal": 800,
    "firePatterns": 80,
    "gradualEnvironmentalChanges": 60,
    "coordinatedShaking": 80,
    "isolatedVibrationSpikes": 60,
    "sensorFailureAndMissing": "handled by validity rules; not imputed/scored"
  },
  "anomalyDetectionMetrics": {
    "precision": 0.9588,
    "recall": 0.9964,
    "f1": 0.9772,
    "falsePositiveRate": 0.015,
    "confusionMatrixTN_FP_FN_TP": [
      [
        788,
        12
      ],
      [
        1,
        279
      ]
    ]
  },
  "syntheticFireAnomalyDetectionDelaySeconds": 1,
  "limitations": [
    "Synthetic-only observations; metrics do not estimate real-world detection performance.",
    "Anomaly scores are uncalibrated and do not classify incidents or represent probabilities.",
    "Detection delay measures first model outlier only, not rule persistence or incident creation."
  ]
}
```
