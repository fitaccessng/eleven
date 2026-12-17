from random import Random

from . import (
    AbilityGenerator,
    AttributeGenerator,
    CareerEngine,
    CareerRecord,
    DevelopmentConfig,
    DevelopmentEngine,
    FitnessEngine,
    FitnessState,
    FormEngine,
    FormState,
    InjuryEngine,
    MatchContext,
    MatchEnginePlayerIntegration,
    MatchPlayerInput,
    MoraleEngine,
    MoraleState,
    PerformanceCalculator,
    Personality,
    PlayingStyleGenerator,
    PositionGenerator,
    PotentialGenerator,
    ProgressionEngine,
    ProgressionSnapshot,
    RecoveryEngine,
    RecoveryState,
    TrainingEngine,
    TrainingProgramme,
    age_development_factor,
    calculate_market_value,
    calculate_match_rating,
    calculate_physical_decline,
    development_trajectory,
    fatigue_performance_multiplier,
    generate_player,
    is_peak_age,
    market_value_for_public_response,
    personality_modifier,
    retirement_decision,
    should_consider_retirement,
    validate_generated_player,
)


def run_engine_smoke_checks() -> list[str]:
    rng = Random(2026)
    generated = generate_player(seed=2026)
    validate_generated_player(generated)
    attributes = generated["attribute_records"]
    position = generated["position_records"][0]["position"]

    assert 20 <= AbilityGenerator(rng).generate(22) <= 89
    assert PotentialGenerator(rng).generate(22, generated["current_ability"]) >= generated["current_ability"]
    assert AttributeGenerator(rng).generate(60, 80, 20, position)
    assert PositionGenerator(rng).generate()
    assert PlayingStyleGenerator(rng).generate()
    assert 0 < age_development_factor(20)

    developed, _ = DevelopmentEngine(rng).progress_attributes(
        dict(attributes), generated["true_potential"], generated["current_ability"], 20,
        DevelopmentConfig(),
    )
    trained = TrainingEngine().apply(
        developed, TrainingProgramme("Smoke", "balanced"), rng,
    )
    assert trained
    assert FitnessEngine().recover(
        FitnessEngine().apply_match(FitnessState(), 45), rest_days=2,
    ).fitness > 0
    assert fatigue_performance_multiplier(100) < 1

    injury = InjuryEngine().evaluate(60, 40, 90, random_seed=2026)
    recovery = RecoveryEngine().advance(
        RecoveryState(injury.duration_days, injury.severity), days=injury.duration_days,
    )
    assert RecoveryEngine().return_to_match(recovery)

    morale = MoraleEngine().update_playing_time(MoraleState(), 90)
    form = FormEngine().add_rating(FormState(), 7.0)
    assert 0 <= morale.morale <= 100 and 0 <= form.form <= 100
    assert 0.75 <= personality_modifier(Personality()) <= 1.25
    assert 1.0 <= calculate_match_rating(60, 0.9, 60, 60) <= 10.0
    context = MatchContext(minutes=90, opponent_strength=50, team_chemistry=60, match_conditions=70)
    result = PerformanceCalculator().calculate(attributes, position, 90, 60, 60, context, seed=2026)
    integrated = MatchEnginePlayerIntegration().calculate_lineup_performance(
        [{
            "player_id": 1, "attributes": attributes, "position": position,
            "fitness": 90, "morale": 60, "form": 60, "minutes": 90,
        }],
        context,
        seed=2026,
    )
    assert result.match_rating == integrated[0]["match_rating"]
    assert MatchPlayerInput(player_id=1, position=position, minutes=90).minutes == 90

    assert calculate_market_value(60, 80, 20, position) > 0
    assert market_value_for_public_response(
        current_ability=60, estimated_potential=80, age=20, position=position,
    ) > 0
    assert development_trajectory(60, 80, 20)
    assert calculate_physical_decline(36) > 0
    assert ProgressionEngine().age_player(
        ProgressionSnapshot(35, 60, attributes, 80), Random(2026),
    )["age"] == 36

    career = CareerEngine().record_match(CareerRecord(), goals=1, club="Smoke FC")
    assert career.goals == 1
    assert is_peak_age(26)
    assert should_consider_retirement(39, 40)
    assert retirement_decision(40, 40)
    return ["generation", "validation", "attributes", "ability", "positions", "styles", "potential",
            "development", "training", "fitness", "fatigue", "injuries", "recovery", "morale",
            "form", "personality", "match_rating", "performance", "match_integration", "valuation",
            "market_value", "progression", "career", "lifecycle", "retirement"]


if __name__ == "__main__":
    checked = run_engine_smoke_checks()
    print(f"Player engine smoke checks passed: {len(checked)} checks")
    for engine_name in checked:
        print(f"  PASS {engine_name}")
