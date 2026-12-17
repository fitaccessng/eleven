from dataclasses import dataclass

from app.engines.player_engine.performance import MatchContext
from app.engines.player_engine.performance_calculator import PerformanceCalculator


@dataclass(frozen=True)
class MatchPlayerInput:
    player_id: int
    position: str
    minutes: int
    tactical_bonus: int = 0


class MatchEnginePlayerIntegration:
    """Server-side bridge consumed by a match engine; clients never submit ratings."""

    def calculate_lineup_performance(self, players: list[dict], context: MatchContext,
                                     seed: int | None = None) -> list[dict]:
        rng_seed = seed
        results = []
        for offset, player in enumerate(players):
            attributes = player["attributes"]
            result = PerformanceCalculator().calculate(
                attributes=attributes,
                position=player["position"],
                fitness=player["fitness"],
                morale=player["morale"],
                form=player["form"],
                context=MatchContext(
                    minutes=player["minutes"],
                    tactical_bonus=context.tactical_bonus,
                    opponent_strength=context.opponent_strength,
                    team_chemistry=context.team_chemistry,
                    match_conditions=context.match_conditions,
                ),
                seed=None if rng_seed is None else rng_seed + offset,
            )
            results.append({
                "player_id": player["player_id"],
                "match_rating": result.match_rating,
                "goals": result.goals,
                "assists": result.assists,
                "pass_accuracy": result.pass_accuracy,
                "tackles": result.tackles,
                "interceptions": result.interceptions,
                "saves": result.saves,
                "chances_created": result.chances_created,
                "distance_covered_km": result.distance_covered_km,
            })
        return results
