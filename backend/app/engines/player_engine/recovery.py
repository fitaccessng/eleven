from dataclasses import dataclass


@dataclass
class RecoveryState:
    injury_days_remaining: int = 0
    severity: str = "None"


class RecoveryEngine:
    def advance(self, state: RecoveryState, days: int = 1, medical_quality: int = 50) -> RecoveryState:
        progress = days * (1 + medical_quality // 50)
        state.injury_days_remaining = max(0, state.injury_days_remaining - progress)
        if state.injury_days_remaining == 0:
            state.severity = "None"
        return state

    def return_to_training(self, state: RecoveryState) -> bool:
        return state.injury_days_remaining <= 7

    def return_to_match(self, state: RecoveryState) -> bool:
        return state.injury_days_remaining == 0
