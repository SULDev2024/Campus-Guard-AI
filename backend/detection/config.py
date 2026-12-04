from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass(frozen=True, slots=True)
class DetectionConfig:
    stale_after_seconds: float = 5.0
    rolling_window: int = 30
    fire_warning_temperature_c: float = 32.0
    fire_warning_smoke_index: float = 12.0
    fire_warning_temperature_rate_c_per_second: float = 1.2
    fire_warning_smoke_rate_per_second: float = 1.5
    fire_high_temperature_c: float = 42.0
    fire_high_smoke_index: float = 15.0
    fire_critical_temperature_c: float = 70.0
    fire_critical_smoke_index: float = 45.0
    fire_critical_temperature_rate_c_per_second: float = 2.0
    fire_warning_persistence: int = 2
    fire_high_persistence: int = 3
    fire_critical_persistence: int = 3
    shaking_sensor_threshold_g: float = 0.06
    shaking_high_threshold_g: float = 0.12
    shaking_critical_threshold_g: float = 0.25
    shaking_min_sensors: int = 3
    shaking_min_floors: int = 2
    shaking_warning_persistence: int = 3
    shaking_high_persistence: int = 3
    shaking_critical_persistence: int = 4
    co2_warning_ppm: float = 1600.0
    co2_high_ppm: float = 2500.0
    co2_persistence: int = 3
    occupancy_near_capacity_fraction: float = 0.95
    occupancy_persistence: int = 4
    incident_recovery_persistence: int = 5
    model_seed: int = 42
    model_training_samples: int = 2000
    model_contamination: float = 0.02
    model_version: str = "campusguard-iforest-v1"
    model_path: str = str((__import__("pathlib").Path(__file__).resolve().parents[1] / "artifacts" / "anomaly_models.joblib"))
    assessment_persist_seconds: float = 5.0
    anomaly_event_persistence: int = 3
    anomaly_min_score: float = 0.08

    @classmethod
    def from_environment(cls) -> "DetectionConfig":
        return cls(
            stale_after_seconds=float(os.getenv("CAMPUSGUARD_DETECTION_STALE_SECONDS", "5")),
            rolling_window=max(5, int(os.getenv("CAMPUSGUARD_DETECTION_WINDOW", "30"))),
            incident_recovery_persistence=max(2, int(os.getenv("CAMPUSGUARD_INCIDENT_RECOVERY_TICKS", "5"))),
            fire_warning_persistence=max(1, int(os.getenv("CAMPUSGUARD_FIRE_WARNING_TICKS", "2"))),
            fire_high_persistence=max(1, int(os.getenv("CAMPUSGUARD_FIRE_HIGH_TICKS", "3"))),
            fire_critical_persistence=max(1, int(os.getenv("CAMPUSGUARD_FIRE_CRITICAL_TICKS", "3"))),
            shaking_warning_persistence=max(1, int(os.getenv("CAMPUSGUARD_SHAKING_WARNING_TICKS", "3"))),
            shaking_high_persistence=max(1, int(os.getenv("CAMPUSGUARD_SHAKING_HIGH_TICKS", "3"))),
            shaking_critical_persistence=max(1, int(os.getenv("CAMPUSGUARD_SHAKING_CRITICAL_TICKS", "4"))),
            anomaly_event_persistence=max(1, int(os.getenv("CAMPUSGUARD_ANOMALY_EVENT_TICKS", "3"))),
        )


DEFAULT_CONFIG = DetectionConfig.from_environment()
