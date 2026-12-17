from random import Random


class AbilityGenerator:
    def __init__(self, rng: Random):
        self.rng = rng

    def generate(self, age: int) -> int:
        peak_modifier = 12 if 24 <= age <= 29 else (4 if age < 24 else -3)
        value = int(self.rng.gauss(52 + peak_modifier, 12))
        return max(20, min(89, value))
