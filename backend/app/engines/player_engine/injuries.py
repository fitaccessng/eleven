from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class InjuryResult:
    injured: bool
    severity: str = "None"
    duration_days: int = 0


SEVERITY_DAYS = {"Minor": (3, 10), "Moderate": (11, 28), "Severe": (29, 90)}


class InjuryEngine:
    def evaluate(self, fitness: int, fatigue: int, minutes_load: int, random_seed: int | None = None) -> InjuryResult:
        rng = Random(random_seed)
        risk = max(0.0, (100 - fitness) * 0.002 + fatigue * 0.0015 + max(0, minutes_load - 90) * 0.0008)
        if rng.random() >= min(0.45, risk):
            return InjuryResult(False)
        roll = rng.random()
        severity = "Minor" if roll < 0.65 else ("Moderate" if roll < 0.92 else "Severe")
        low, high = SEVERITY_DAYS[severity]
        return InjuryResult(True, severity, rng.randint(low, high))
