from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EmergencyPolicy:
    warning_penalty_m: float = 18.0
    unknown_penalty_m: float = 35.0
    congestion_penalty_max_m: float = 24.0
    walking_speed_mps: float = 1.0
    stairs_allowed: bool = True
    elevators_allowed: bool = False
    occupancy_congestion_enabled: bool = True
    demonstration_capacity_people: float = 60.0


POLICY = EmergencyPolicy()
