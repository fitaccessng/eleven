from random import Random


class PotentialGenerator:
    def __init__(self, rng: Random):
        self.rng = rng

    def generate(self, age: int, current_ability: int) -> int:
        headroom = max(4, 35 - max(0, age - 20) * 2)
        if age >= 34:
            headroom = min(headroom, 8)
        return min(99, max(current_ability, current_ability + int(self.rng.gauss(headroom, 5))))
