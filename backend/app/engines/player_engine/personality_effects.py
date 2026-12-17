from dataclasses import dataclass


@dataclass(frozen=True)
class Personality:
    professionalism: int = 50
    determination: int = 50


def personality_modifier(personality: Personality) -> float:
    score = personality.professionalism * 0.45 + personality.determination * 0.55
    return max(0.75, min(1.25, 0.75 + score / 200))
