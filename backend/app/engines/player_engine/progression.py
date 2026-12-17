from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class ProgressionSnapshot:
    age: int
    current_ability: int
    attributes: dict
    estimated_potential: int


def calculate_physical_decline(age: int, base_decline: float = 1.0) -> float:
    if age < 30:
        return 0.0
    if age <= 32:
        return 0.15 * base_decline
    if age <= 35:
        return 0.45 * base_decline
    return 0.75 * base_decline


class ProgressionEngine:
    def age_player(self, snapshot: ProgressionSnapshot, rng: Random | None = None) -> dict:
        rng = rng or Random()
        updated = dict(snapshot.attributes)
        decline = calculate_physical_decline(snapshot.age + 1)
        physical_names = ("pace", "stamina", "physicality", "strength")
        for name in physical_names:
            loss = int(round(decline))
            if loss and rng.random() < decline:
                updated[name] = max(1, updated[name] - loss)

        ability = int(round(sum(updated[name] for name in (
            "passing", "shooting", "dribbling", "defending", "physicality",
        )) / 5))
        return {"age": snapshot.age + 1, "attributes": updated, "current_ability": ability,
                "estimated_potential": snapshot.estimated_potential}
