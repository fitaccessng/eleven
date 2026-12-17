from app.engines.player_engine.generator import NAME_POOLS, generate_player


def test_supplied_name_pools_generate_realistic_scoped_names():
    expected_countries = {
        "Nigeria", "Ghana", "Senegal", "Morocco", "Egypt", "South Africa",
        "Cameroon", "Ivory Coast", "England", "France", "Spain", "Germany",
        "Italy", "Brazil", "Argentina", "United States", "Mexico", "Japan",
        "South Korea", "Australia", "Portugal", "Netherlands",
    }
    assert set(NAME_POOLS) == expected_countries

    seen_ages = set()
    seen_nationalities = set()
    seen_full_names = set()
    for seed in range(2000):
        player = generate_player(seed=seed)
        assert 15 <= player["age"] <= 23
        seen_ages.add(player["age"])
        seen_nationalities.add(player["nationality"])
        seen_full_names.add(f"{player['first_name']} {player['last_name']}")

    assert seen_ages == set(range(15, 24))
    assert seen_nationalities == expected_countries
    assert len(seen_full_names) > 100
