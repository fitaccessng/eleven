from pydantic import BaseModel, Field


class MatchLineupPlayer(BaseModel):
    player_id: int
    position: str
    minutes: int = Field(ge=0, le=120)
    tactical_bonus: int = Field(default=0, ge=-20, le=20)


class MatchLineupRequest(BaseModel):
    opponent_strength: int = Field(default=50, ge=1, le=99)
    team_chemistry: int = Field(default=50, ge=0, le=100)
    match_conditions: int = Field(default=50, ge=0, le=100)
    seed: int | None = None
    players: list[MatchLineupPlayer]
