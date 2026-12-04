from dataclasses import dataclass, asdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
@dataclass(frozen=True)
class EvaluationConfig:
    version: str = '8.2.1'
    mode: str = 'full'
    seeds: tuple = (701, 1701, 2701)
    repetitions: int = 5
    api_repetitions: int = 20
    normal_seconds: int = 180
    sequence_seconds: int = 65
    warmup: int = 3
    output: str = str(ROOT / 'evaluation_results')
    def to_dict(self): return asdict(self)
