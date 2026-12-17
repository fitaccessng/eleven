from typing import Literal

from pydantic import BaseModel, Field, model_validator


class SquadPlanUpdate(BaseModel):
    formation: Literal["4-4-2", "4-3-3", "4-2-3-1", "3-5-2", "5-3-2"]
    tactic: Literal["balanced", "possession", "high_press", "counter_attack"]
    starting_player_ids: list[int] = Field(max_length=11)
    substitute_player_ids: list[int] = Field(max_length=7)

    @model_validator(mode="after")
    def validate_unique_players(self):
        all_ids = self.starting_player_ids + self.substitute_player_ids
        if len(all_ids) != len(set(all_ids)):
            raise ValueError("A player can only occupy one squad slot")
        return self
