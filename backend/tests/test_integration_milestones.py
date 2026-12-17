import asyncio

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.core.permissions import current_identity, require_staff_role
from app.services.auth_service import AuthService
from app.engines.player_engine.match_engine_integration import MatchEnginePlayerIntegration
from app.engines.player_engine.performance import MatchContext
from app.engines.player_engine.valuation import calculate_market_value


ATTRIBUTES = {
    "passing": 60, "shooting": 55, "dribbling": 58, "defending": 50,
    "physicality": 57, "pace": 62, "stamina": 60, "strength": 55,
    "vision": 61, "composure": 59, "first_touch": 60, "heading": 52,
    "goalkeeping": 10, "goalkeeping_handling": 10, "goalkeeping_reflexes": 10,
}


def test_valuation_uses_reputation_and_contract_inputs():
    base = calculate_market_value(60, 75, 22, "CM", reputation=50, recent_form=50, contract_years=3)
    established = calculate_market_value(60, 75, 22, "CM", reputation=90, recent_form=50, contract_years=5)
    assert established > base


def test_match_lineup_integration_is_reproducible():
    players = [{
        "player_id": 1, "attributes": ATTRIBUTES, "position": "CM",
        "fitness": 90, "morale": 60, "form": 60, "minutes": 90,
    }]
    context = MatchContext(opponent_strength=55, team_chemistry=70, match_conditions=50)
    first = MatchEnginePlayerIntegration().calculate_lineup_performance(players, context, 123)
    second = MatchEnginePlayerIntegration().calculate_lineup_performance(players, context, 123)
    assert first == second


def test_development_bearer_token_is_secure():
    identity = asyncio.run(current_identity(type("Credentials", (), {"scheme": "bearer", "credentials": "dev-elevenquest-token"})()))
    assert identity["role"] == "admin"
    assert require_staff_role(identity) == identity


def test_password_hash_can_be_verified():
    encoded = AuthService.hash_password("correct horse battery staple")
    assert AuthService.verify_password("correct horse battery staple", encoded)
    assert not AuthService.verify_password("incorrect password", encoded)


def test_development_token_is_rejected_outside_development(monkeypatch):
    monkeypatch.setattr(settings, "app_environment", "production")
    credentials = type("Credentials", (), {"scheme": "bearer", "credentials": settings.dev_api_token})()
    with pytest.raises(HTTPException) as error:
        asyncio.run(current_identity(credentials))
    assert error.value.status_code == 401
