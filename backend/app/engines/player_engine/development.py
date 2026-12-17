from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class DevelopmentConfig:
    coaching_quality: int = 50
    facility_quality: int = 50
    playing_time: int = 50
    professionalism: int = 50
    determination: int = 50
    programme_intensity: int = 50


def age_development_factor(age: int) -> float:
    if 16 <= age <= 20:
        return 1.25
    if age <= 23:
        return 1.10
    if age <= 27:
        return 0.85
    if age <= 30:
        return 0.55
    if age <= 34:
        return 0.25
    return 0.05


class DevelopmentEngine:
    def __init__(self, rng: Random | None = None):
        self.rng = rng or Random()

    def progress_attributes(self, attributes: dict, true_potential: int, current_ability: int,
                             age: int, config: DevelopmentConfig) -> tuple[dict, dict]:
        factor = age_development_factor(age)
        environment = (
            config.coaching_quality * 0.24
            + config.facility_quality * 0.16
            + config.playing_time * 0.22
            + config.professionalism * 0.12
            + config.determination * 0.16
            + config.programme_intensity * 0.10
        ) / 100
        ceiling = min(99, true_potential)
        updated = dict(attributes)
        changes = {}
        base_ability = sum(updated[name] for name in (
            "passing", "shooting", "dribbling", "defending", "physicality",
        )) / 5

        for name, value in updated.items():
            if name == "goalkeeping":
                continue
            if base_ability > ceiling:
                break
            raw_gain = factor * (1.15 - max(0, value - true_potential) / 100) * environment
            gain = int(round(raw_gain + self.rng.uniform(-0.35, 0.55)))
            if age >= 31:
                gain -= 1 if self.rng.random() < 0.18 else 0
            if value >= ceiling:
                gain = min(gain, 0)
            gain = max(-2, min(2, gain))
            if gain:
                updated[name] = max(1, min(99, value + gain))
                changes[name] = updated[name] - value

        updated_ability = int(round(sum(updated[name] for name in (
            "passing", "shooting", "dribbling", "defending", "physicality",
        )) / 5))
        updated_ability = min(current_ability + 3, updated_ability, true_potential)
        return updated, changes
