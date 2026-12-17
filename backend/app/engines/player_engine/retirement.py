def retirement_decision(age: int, current_ability: int, injury_days_remaining: int = 0) -> bool:
    if age >= 40:
        return True
    if age >= 37 and (current_ability < 40 or injury_days_remaining >= 60):
        return True
    return False
