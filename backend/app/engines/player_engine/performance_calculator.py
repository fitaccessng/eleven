from random import Random

from app.engines.player_engine.match_rating import calculate_match_rating
from app.engines.player_engine.performance import MatchContext, PerformanceResult


class PerformanceCalculator:
    def calculate(self, attributes: dict, position: str, fitness: int, morale: int,
                  form: int, context: MatchContext, seed: int | None = None) -> PerformanceResult:
        rng = Random(seed)
        technical = sum(attributes[name] for name in ("passing", "shooting", "dribbling", "first_touch", "vision")) / 5
        physical = sum(attributes[name] for name in ("physicality", "pace", "stamina", "strength")) / 4
        mental = sum(attributes[name] for name in ("composure", "vision", "first_touch")) / 3
        attribute_score = technical * 0.42 + physical * 0.28 + mental * 0.30
        rating = calculate_match_rating(
            attribute_score, fitness / 100, morale, form,
            context.tactical_bonus, context.opponent_strength,
            context.team_chemistry, context.match_conditions,
        )
        playing_fraction = context.minutes / 90
        goal_chance = attributes["shooting"] / 99 * 0.45 * playing_fraction
        assist_chance = attributes["passing"] / 99 * 0.42 * playing_fraction
        goals = sum(rng.random() < goal_chance for _ in range(2))
        assists = sum(rng.random() < assist_chance for _ in range(2))
        pass_accuracy = max(35.0, min(99.0, attributes["passing"] * 0.82 + mental * 0.18 + rng.uniform(-4, 4)))
        tackles = int(round(attributes["defending"] * playing_fraction * rng.uniform(0.04, 0.12)))
        interceptions = int(round(attributes["vision"] * playing_fraction * rng.uniform(0.03, 0.08)))
        saves = int(round(attributes["goalkeeping"] * playing_fraction * rng.uniform(0.02, 0.08))) if position == "GK" else 0
        chances_created = int(round(attributes["passing"] * playing_fraction * rng.uniform(0.03, 0.07)))
        distance = round(physical * 0.105 * playing_fraction + rng.uniform(-0.8, 0.8), 1)
        return PerformanceResult(
            rating, goals, assists, round(pass_accuracy, 1), tackles,
            interceptions, saves, chances_created, max(0.0, distance),
        )
