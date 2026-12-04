from __future__ import annotations

from pathlib import Path
import json

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

from .anomaly_model import IsolationForestModels
from .config import DetectionConfig


def evaluate() -> dict:
    config = DetectionConfig(model_path=str(Path(__file__).with_name("_evaluation_unused.joblib")))
    models = IsolationForestModels(config)
    models.train()
    rng = np.random.default_rng(701)
    env_normal, vib_normal = models._synthetic_normal(702, 400)
    env_fire = np.column_stack([
        rng.uniform(35, 105, 80), rng.uniform(1.3, 4.5, 80), rng.uniform(12, 90, 80),
        rng.uniform(1.5, 5, 80), rng.uniform(450, 1800, 80), rng.uniform(28, 90, 80), rng.uniform(10, 80, 80)])
    env_gradual = np.column_stack([rng.uniform(28, 38, 60), rng.uniform(0.05, 0.4, 60), rng.uniform(2, 7, 60),
        rng.uniform(-0.1, 0.4, 60), rng.uniform(700, 1600, 60), rng.uniform(25, 34, 60), rng.uniform(2, 6, 60)])
    vib_coordinated = np.column_stack([rng.uniform(0.08, 0.45, 80), rng.uniform(0.14, 0.55, 80),
        rng.uniform(0.04, 0.18, 80), rng.uniform(0.6, 1, 80), rng.uniform(0.6, 1, 80)])
    vib_isolated = np.column_stack([rng.uniform(0.005, 0.02, 60), rng.uniform(0.08, 0.5, 60),
        rng.uniform(0.02, 0.15, 60), rng.uniform(0, 0.2, 60), rng.uniform(0, 0.16, 60)])

    # Evaluation positives are synthetic outlier patterns; missing/failure have no feature vector
    # and are evaluated through sensor-health rules instead of being imputed as zero.
    labels = np.concatenate([np.zeros(len(env_normal)), np.ones(len(env_fire)), np.ones(len(env_gradual)),
                             np.zeros(len(vib_normal)), np.ones(len(vib_coordinated)), np.ones(len(vib_isolated))]).astype(int)
    predictions = []
    env_pred = models.models["environment"].predict(np.vstack([env_normal, env_fire, env_gradual]))
    vib_pred = models.models["vibration"].predict(np.vstack([vib_normal, vib_coordinated, vib_isolated]))
    predictions.extend((env_pred == -1).astype(int).tolist())
    predictions.extend((vib_pred == -1).astype(int).tolist())
    matrix = confusion_matrix(labels, predictions, labels=[0, 1]).tolist()

    # Measure first outlier among consecutive fire-like samples; no incident classification implied.
    delay = None
    for second in range(1, 36):
        fire_sample = [23 + second * 1.7, 1.7, min(90, 2 + second * 2.1), 2.1, 650, 23 + second * 1.2, min(80, 2 + second * 1.8)]
        if models.score_environment(fire_sample)["isAnomaly"]:
            delay = second
            break
    tn, fp, fn, tp = matrix[0][0], matrix[0][1], matrix[1][0], matrix[1][1]
    results = {
        "title": "CampusGuard synthetic anomaly evaluation",
        "modelVersion": config.model_version,
        "seed": 701,
        "trainingObservationsPerModel": config.model_training_samples,
        "evaluationObservations": int(len(labels)),
        "syntheticEvaluationMix": {"normal": 800, "firePatterns": 80, "gradualEnvironmentalChanges": 60,
                                   "coordinatedShaking": 80, "isolatedVibrationSpikes": 60,
                                   "sensorFailureAndMissing": "handled by validity rules; not imputed/scored"},
        "anomalyDetectionMetrics": {"precision": round(float(precision_score(labels, predictions, zero_division=0)), 4),
                                    "recall": round(float(recall_score(labels, predictions, zero_division=0)), 4),
                                    "f1": round(float(f1_score(labels, predictions, zero_division=0)), 4),
                                    "falsePositiveRate": round(fp / (fp + tn), 4) if fp + tn else 0,
                                    "confusionMatrixTN_FP_FN_TP": matrix},
        "syntheticFireAnomalyDetectionDelaySeconds": delay,
        "limitations": ["Synthetic-only observations; metrics do not estimate real-world detection performance.",
                        "Anomaly scores are uncalibrated and do not classify incidents or represent probabilities.",
                        "Detection delay measures first model outlier only, not rule persistence or incident creation."],
    }
    report_path = Path(__file__).with_name("evaluation_report.md")
    report_path.write_text("# CampusGuard Synthetic Anomaly Evaluation\n\n```json\n" + json.dumps(results, indent=2) + "\n```\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
