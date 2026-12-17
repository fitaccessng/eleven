def calculate_match_rating(attribute_score: float, fitness: float, morale: float,
                           form: float, tactical_bonus: int = 0,
                           opponent_strength: int = 50, chemistry: int = 50,
                           conditions: int = 50) -> float:
    modifier = (
        fitness * 0.30
        + morale / 100 * 0.12
        + form / 100 * 0.12
        + chemistry / 100 * 0.08
        + conditions / 100 * 0.04
        + tactical_bonus / 100
        - max(0, opponent_strength - 50) / 500
    )
    rating = 5.0 + (attribute_score - 50) / 20 + modifier
    return round(max(1.0, min(10.0, rating)), 2)
