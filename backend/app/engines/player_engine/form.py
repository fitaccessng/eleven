from dataclasses import dataclass


@dataclass
class FormState:
    form: int = 50
    recent_ratings: tuple[float, ...] = ()


class FormEngine:
    def add_rating(self, state: FormState, rating: float) -> FormState:
        ratings = (*state.recent_ratings, rating)[-5:]
        state.recent_ratings = ratings
        if ratings:
            average = sum(ratings) / len(ratings)
            state.form = max(0, min(100, int(round((average - 5) * 25 + 50))))
        return state

    def performance_multiplier(self, state: FormState) -> float:
        return 0.92 + state.form / 625
