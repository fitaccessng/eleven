from dataclasses import dataclass


@dataclass
class FitnessState:
    fitness: int = 100
    fatigue: int = 0


def clamp(value: int) -> int:
    return max(0, min(100, value))


class FitnessEngine:
    def apply_match(self, state: FitnessState, minutes: int, intensity: int = 70) -> FitnessState:
        loss = int(minutes / 90 * (10 + intensity * 0.12))
        state.fitness = clamp(state.fitness - loss)
        state.fatigue = clamp(state.fatigue + loss)
        return state

    def apply_training(self, state: FitnessState, intensity: int, duration_minutes: int = 90) -> FitnessState:
        loss = int(duration_minutes / 90 * (4 + intensity * 0.08))
        state.fitness = clamp(state.fitness - loss)
        state.fatigue = clamp(state.fatigue + loss)
        return state

    def recover(self, state: FitnessState, recovery_quality: int = 50, rest_days: int = 1) -> FitnessState:
        gain = rest_days * (6 + recovery_quality // 10)
        state.fitness = clamp(state.fitness + gain)
        state.fatigue = clamp(state.fatigue - gain)
        return state

    def performance_multiplier(self, state: FitnessState) -> float:
        return max(0.55, state.fitness / 100 * (1 - state.fatigue / 250))
