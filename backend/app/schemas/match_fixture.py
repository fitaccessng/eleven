from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


class MatchFixtureCreate(BaseModel):
    opponent_name: str = Field(min_length=1, max_length=100)
    kickoff_at: datetime

    @field_validator("opponent_name")
    @classmethod
    def clean_opponent_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Opponent name is required")
        return cleaned

    @field_validator("kickoff_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Kickoff time must include a timezone")
        return value.astimezone(timezone.utc)


class MatchFixtureResponse(BaseModel):
    id: int
    opponent_name: str
    kickoff_at: datetime
    status: str
    opponent_organisation_id: int | None = None
    home_score: int | None = None
    away_score: int | None = None

    model_config = {"from_attributes": True}
