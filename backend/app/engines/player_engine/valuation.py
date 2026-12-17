def development_trajectory(current_ability: int, estimated_potential: int, age: int) -> str:
    headroom = estimated_potential - current_ability
    if age <= 23 and headroom >= 8:
        return "High growth"
    if headroom >= 4:
        return "Growing"
    if age >= 30:
        return "Declining"
    return "Stable"


def calculate_market_value(current_ability: int, estimated_potential: int, age: int,
                          position: str, reputation: int = 100,
                          recent_form: int = 50, contract_years: int = 3) -> int:
    """Calculate a balanced academy valuation in USD.

    Base 5,000,000 club balances support player values from academy prospects to
    elite first-team players without making every high-potential youth overpriced.
    """
    ability_gap = max(0, estimated_potential - current_ability)

    base_value = 180_000 + (current_ability - 15) * 42_000
    potential_uplift = ability_gap * 26_000
    academy_factor = 1.18 if age <= 18 else (1.10 if age <= 21 else (1.03 if age <= 23 else 0.85))
    position_factor = 1.12 if position in {"ST", "LW", "RW", "CAM", "CM"} else 1.0

    reputation_factor = 0.90 + max(0, min(100, reputation)) * 0.001
    form_factor = 0.94 + max(0, min(100, recent_form)) * 0.0012
    contract_factor = 0.90 + max(1, min(5, contract_years)) * 0.025

    value = (base_value + potential_uplift) * academy_factor * position_factor
    value *= reputation_factor * form_factor * contract_factor

    if current_ability >= 90:
        value *= 1.22
    elif current_ability >= 85:
        value *= 1.12
    elif current_ability >= 75:
        value *= 1.08

    value = min(value, 6_500_000)
    return max(75_000, int(round(value / 5_000) * 5_000))
