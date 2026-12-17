from app.engines.player_engine.valuation import calculate_market_value


def market_value_for_public_response(**kwargs) -> int:
    # Public values intentionally accept only estimated_potential, never true_potential.
    return calculate_market_value(**kwargs)
