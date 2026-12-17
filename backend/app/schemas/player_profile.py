from pydantic import BaseModel

from app.schemas.player import AttributeResponse, PositionResponse, StyleResponse


class PlayerProfileResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    age: int
    nationality: str
    preferred_foot: str
    current_ability: int
    portrait_url: str | None = None
    attributes: AttributeResponse | None = None
    positions: list[PositionResponse] = []
    styles: list[StyleResponse] = []
    engine_report: dict | None = None
    engine_runs: list[dict] = []

    model_config = {'from_attributes': True}
