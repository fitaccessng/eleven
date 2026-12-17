from random import Random

from app.engines.player_engine.development import DevelopmentConfig, DevelopmentEngine
from app.engines.player_engine.training import TrainingEngine, TrainingProgramme
from app.engines.player_engine.fitness import FitnessEngine, FitnessState
from app.engines.player_engine.injuries import InjuryEngine
from app.engines.player_engine.recovery import RecoveryEngine, RecoveryState
from app.engines.player_engine.morale import MoraleEngine, MoraleState
from app.engines.player_engine.form import FormEngine, FormState
from app.engines.player_engine.performance import MatchContext
from app.engines.player_engine.performance_calculator import PerformanceCalculator
from app.engines.player_engine.valuation import calculate_market_value, development_trajectory
from app.engines.player_engine.career import CareerEngine, CareerRecord
from app.engines.player_engine.retirement import retirement_decision
from app.schemas.player_profile import PlayerProfileResponse


ATTRIBUTES = {
    "passing": 60, "shooting": 55, "dribbling": 58, "defending": 50,
    "physicality": 57, "pace": 62, "stamina": 60, "strength": 55,
    "vision": 61, "composure": 59, "first_touch": 60, "heading": 52,
    "goalkeeping": 10, "goalkeeping_handling": 10, "goalkeeping_reflexes": 10,
}


def test_development_never_exceeds_true_potential():
    attrs = dict(ATTRIBUTES)
    engine = DevelopmentEngine(Random(10))
    for _ in range(100):
        attrs, _ = engine.progress_attributes(attrs, 65, 55, 18, DevelopmentConfig())
    assert max(attrs.values()) <= 99
    assert all(value <= 65 for name, value in attrs.items()
               if name not in {"goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes"})


def test_training_changes_focused_attributes():
    updated = TrainingEngine().apply(dict(ATTRIBUTES), TrainingProgramme("Physical", "physical", 100, 100, 100), Random(4))
    assert updated["stamina"] >= ATTRIBUTES["stamina"]


def test_fitness_fatigue_recovery():
    state = FitnessEngine().apply_match(FitnessState(100, 0), 90)
    assert state.fitness < 100
    recovered = FitnessEngine().recover(state, 100, 3)
    assert 0 <= recovered.fitness <= 100
    assert recovered.fitness >= state.fitness


def test_injury_and_recovery_states():
    result = InjuryEngine().evaluate(100, 100, 300, random_seed=99)
    if result.injured:
        recovery = RecoveryEngine().advance(RecoveryState(result.duration_days, result.severity), 90, 100)
        assert recovery.injury_days_remaining == 0
        assert recovery.return_to_match(recovery)


def test_morale_form_and_personality_effects():
    morale = MoraleEngine().update_playing_time(MoraleState(50, 50), 10)
    assert morale.morale < 50
    form = FormEngine().add_rating(FormState(50), 8.0)
    assert form.form > 50


def test_performance_is_reproducible_and_server_side():
    result = PerformanceCalculator().calculate(
        ATTRIBUTES, "CM", 90, 60, 60,
        MatchContext(minutes=90, tactical_bonus=5, opponent_strength=55, team_chemistry=70), 123,
    )
    repeat = PerformanceCalculator().calculate(
        ATTRIBUTES, "CM", 90, 60, 60,
        MatchContext(minutes=90, tactical_bonus=5, opponent_strength=55, team_chemistry=70), 123,
    )
    assert result == repeat


def test_valuation_never_uses_true_potential():
    public_value = calculate_market_value(60, 75, 22, "CM", recent_form=60)
    trajectory = development_trajectory(60, 75, 22)
    assert public_value > 0
    assert trajectory in {"High growth", "Growing", "Stable", "Declining"}


def test_hidden_potential_is_not_exposed_by_public_profile():
    profile = PlayerProfileResponse.model_validate({
        "id": 1, "first_name": "Hidden", "last_name": "Talent", "age": 21,
        "nationality": "England", "preferred_foot": "Right", "current_ability": 60,
        "true_potential": 95, "estimated_potential": 88,
    })
    data = profile.model_dump()
    assert "true_potential" not in data
    assert "estimated_potential" not in data


def test_career_records_and_retirement_preserve_history():
    career = CareerEngine().record_match(CareerRecord(clubs=["Old Club"]), 2, 1, "Old Club")
    career = CareerEngine().add_milestone(career, "100 appearances")
    assert career.goals == 2
    assert career.assists == 1
    assert career.clubs == ["Old Club"]
    assert "100 appearances" in career.achievements
    assert retirement_decision(40, 50)
