from random import Random


class PositionGenerator:
    POSITIONS = ["GK", "RB", "LB", "CB", "DM", "CM", "AM", "RW", "LW", "ST"]

    def __init__(self, rng: Random):
        self.rng = rng

    def generate(self) -> list[dict]:
        primary = self.rng.choice(self.POSITIONS)
        alternatives = self.rng.sample([p for p in self.POSITIONS if p != primary], self.rng.randint(0, 2))
        return ([{"position": primary, "familiarity": self.rng.randint(85, 100), "is_primary": True}] +
                [{"position": p, "familiarity": self.rng.randint(45, 75), "is_primary": False} for p in alternatives])

    @classmethod
    def positions_for_generation(cls) -> list[str]:
        return cls.POSITIONS
