from pydantic import BaseModel, Field


class AttributeResponse(BaseModel):
    passing: int = Field(ge=1, le=99)
    shooting: int = Field(ge=1, le=99)
    dribbling: int = Field(ge=1, le=99)
    defending: int = Field(ge=1, le=99)
    physicality: int = Field(ge=1, le=99)
    pace: int = Field(ge=1, le=99)
    stamina: int = Field(ge=1, le=99)
    strength: int = Field(ge=1, le=99)
    vision: int = Field(ge=1, le=99)
    composure: int = Field(ge=1, le=99)
    first_touch: int = Field(ge=1, le=99)
    heading: int = Field(ge=1, le=99)
    goalkeeping: int = Field(ge=1, le=99)
    goalkeeping_handling: int = Field(ge=1, le=99)
    goalkeeping_reflexes: int = Field(ge=1, le=99)

    model_config = {'from_attributes': True}


class PositionResponse(BaseModel):
    position: str
    familiarity: int
    is_primary: bool

    model_config = {'from_attributes': True}


class StyleResponse(BaseModel):
    style: str
    suitability: int

    model_config = {'from_attributes': True}
