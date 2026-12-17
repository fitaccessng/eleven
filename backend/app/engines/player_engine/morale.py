from dataclasses import dataclass


@dataclass
class MoraleState:
    morale: int = 50
    confidence: int = 50


class MoraleEngine:
    def update_playing_time(self, state: MoraleState, minutes_per_match: int) -> MoraleState:
        if minutes_per_match >= 75:
            delta = 3
        elif minutes_per_match >= 45:
            delta = 1
        elif minutes_per_match >= 20:
            delta = -2
        else:
            delta = -5
        state.morale = max(0, min(100, state.morale + delta))
        return state

    def apply_team_chemistry(self, state: MoraleState, chemistry: int) -> MoraleState:
        delta = 2 if chemistry >= 70 else (-2 if chemistry < 35 else 0)
        state.morale = max(0, min(100, state.morale + delta))
        return state
