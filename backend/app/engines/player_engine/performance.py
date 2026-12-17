from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class MatchContext:
    minutes: int = 90
    tactical_bonus: int = 0
    opponent_strength: int = 50
    team_chemistry: int = 50
    match_conditions: int = 50


@dataclass(frozen=True)
class PerformanceResult:
    match_rating: float
    goals: int
    assists: int
    pass_accuracy: float
    tackles: int
    interceptions: int
    saves: int
    chances_created: int
    distance_covered_km: float
