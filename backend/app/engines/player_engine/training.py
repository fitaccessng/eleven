from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class TrainingProgramme:
    name: str
    focus: str
    intensity: int = 50
    coaching_quality: int = 50
    facility_quality: int = 50


FOCUSES = {"technical", "physical", "mental", "goalkeeping", "balanced"}


class TrainingEngine:
    def apply(self, attributes: dict, programme: TrainingProgramme, rng: Random | None = None) -> dict:
        rng = rng or Random()
        updated = dict(attributes)
        if programme.intensity < 0 or programme.intensity > 100:
            raise ValueError("Training intensity must be between 0 and 100")
        efficiency = (programme.coaching_quality * 0.6 + programme.facility_quality * 0.4) / 100
        load = 0.35 + programme.intensity / 100 * 0.65
        groups = {
            "technical": ("passing", "shooting", "dribbling", "first_touch", "vision"),
            "physical": ("physicality", "pace", "stamina", "strength", "heading"),
            "mental": ("vision", "composure", "first_touch"),
            "goalkeeping": ("goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes"),
            "balanced": tuple(updated.keys()),
        }
        names = groups.get(programme.focus)
        if names is None:
            raise ValueError("Unknown training focus")
        for name in names:
            gain = 1 if rng.random() < load * efficiency * 0.45 else 0
            if gain:
                updated[name] = min(99, updated[name] + gain)
        return updated
