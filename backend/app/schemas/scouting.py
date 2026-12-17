from datetime import datetime, timezone

from pydantic import BaseModel, model_validator


class ScoutingWindowCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def validate_window(self):
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("Scouting window times must include a timezone")
        if self.ends_at.astimezone(timezone.utc) <= self.starts_at.astimezone(timezone.utc):
            raise ValueError("Scouting window must end after it starts")
        return self
