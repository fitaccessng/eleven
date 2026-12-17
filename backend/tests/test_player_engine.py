import sys
from pathlib import Path

import app.engines.player_engine as player_engine
from app.engines.player_engine.__main__ import run_engine_smoke_checks
from app.engines.player_engine import generate_player
from app.schemas.player_profile import PlayerProfileResponse


def test_every_player_engine_module_is_loaded_from_package():
    package_dir = Path(__file__).parents[1] / "app" / "engines" / "player_engine"
    expected_modules = {
        path.stem for path in package_dir.glob("*.py") if path.stem not in {"__init__", "__main__"}
    }
    exported_modules = {name for name in player_engine.__all__ if name in expected_modules}
    loaded_modules = {
        name.rsplit(".", 1)[-1]
        for name in sys.modules
        if name.startswith("app.engines.player_engine.")
    }

    assert exported_modules == expected_modules
    assert expected_modules <= loaded_modules


def test_all_player_engine_smoke_checks_run():
    checked = run_engine_smoke_checks()
    assert len(checked) == 25
    assert len(set(checked)) == len(checked)


def test_generated_age_range():
    for seed in range(100):
        player = generate_player(seed=seed)
        assert 15 <= player["age"] <= 23


def test_true_potential_not_below_current_ability():
    for seed in range(100):
        player = generate_player(seed=seed)
        assert player["true_potential"] >= player["current_ability"]


def test_goalkeeper_attributes():
    goalkeeper = next(
        generate_player(seed=seed)
        for seed in range(100)
        if generate_player(seed=seed)["position_records"][0]["position"] == "GK"
    )
    attrs = goalkeeper["attribute_records"]
    assert attrs["goalkeeping"] >= 65
    assert attrs["goalkeeping_handling"] >= 65
    assert attrs["goalkeeping_reflexes"] >= 65


def test_hidden_potential_absent_from_normal_profile_serialization():
    profile = PlayerProfileResponse.model_validate({
        "id": 1,
        "first_name": "Test",
        "last_name": "Player",
        "age": 21,
        "nationality": "England",
        "preferred_foot": "Right",
        "current_ability": 60,
        "true_potential": 85,
        "estimated_potential": 82,
    })
    data = profile.model_dump()
    assert "true_potential" not in data
    assert "estimated_potential" not in data
    assert "potential" not in data
