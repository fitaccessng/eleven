from app.engines.player_engine.valuation import calculate_market_value


def test_player_valuation_is_affordable_for_new_club_budget():
    young = calculate_market_value(50, 70, 17, "CM", reputation=100, recent_form=50, contract_years=3)
    prospect = calculate_market_value(65, 82, 19, "ST", reputation=100, recent_form=60, contract_years=3)
    elite = calculate_market_value(90, 94, 22, "ST", reputation=100, recent_form=80, contract_years=3)

    assert 75_000 <= young <= 5_000_000
    assert 75_000 <= prospect <= 5_000_000
    assert elite <= 6_500_000


def test_reputation_and_form_move_value_consistently():
    baseline = calculate_market_value(70, 80, 20, "CM", reputation=100, recent_form=50, contract_years=3)
    stronger = calculate_market_value(70, 80, 20, "CM", reputation=100, recent_form=90, contract_years=3)
    weaker = calculate_market_value(70, 80, 20, "CM", reputation=100, recent_form=20, contract_years=3)

    assert weaker < baseline < stronger
