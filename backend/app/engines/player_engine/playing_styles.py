from random import Random


class PlayingStyleGenerator:
    STYLES = ["Deep-Lying Playmaker", "Ball-Winning Midfielder", "Wing Play", "Target Forward", "Inverted Winger", "Box-to-Box", "Sweeper Keeper"]

    def __init__(self, rng: Random):
        self.rng = rng

    def generate(self) -> list[dict]:
        chosen = self.rng.sample(self.STYLES, self.rng.randint(1, 2))
        return [{"style": name, "suitability": self.rng.randint(50, 90)} for name in chosen]
