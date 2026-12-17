def is_peak_age(age: int) -> bool:
    return 24 <= age <= 29


def should_consider_retirement(age: int, current_ability: int) -> bool:
    return age >= 38 or (age >= 36 and current_ability < 45)
