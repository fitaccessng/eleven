from pydantic import BaseModel, Field


class DevelopmentResponse(BaseModel):
    fitness: int = Field(ge=0, le=100)
    fatigue: int = Field(ge=0, le=100)
    morale: int = Field(ge=0, le=100)
    confidence: int = Field(ge=0, le=100)
    form: int = Field(ge=0, le=100)
    professionalism: int = Field(ge=0, le=100)
    determination: int = Field(ge=0, le=100)
    injury_days_remaining: int = Field(ge=0)
    injury_severity: str
    return_to_training: bool
    return_to_match: bool

    model_config = {"from_attributes": True}


class TrainingRequest(BaseModel):
    name: str = "Standard Training"
    focus: str = Field(default="balanced")
    intensity: int = Field(default=50, ge=0, le=100)
    coaching_quality: int = Field(default=50, ge=0, le=100)
    facility_quality: int = Field(default=50, ge=0, le=100)


class DevelopmentRequest(BaseModel):
    coaching_quality: int = Field(default=50, ge=0, le=100)
    facility_quality: int = Field(default=50, ge=0, le=100)
    playing_time: int = Field(default=50, ge=0, le=100)
    programme_intensity: int = Field(default=50, ge=0, le=100)


class MatchPerformanceRequest(BaseModel):
    minutes: int = Field(default=90, ge=0, le=120)
    tactical_bonus: int = Field(default=0, ge=-20, le=20)
    opponent_strength: int = Field(default=50, ge=1, le=99)
    team_chemistry: int = Field(default=50, ge=0, le=100)
    match_conditions: int = Field(default=50, ge=0, le=100)
    seed: int | None = None


class MatchPerformanceResponse(BaseModel):
    match_rating: float
    goals: int
    assists: int
    pass_accuracy: float
    tackles: int
    interceptions: int
    saves: int
    chances_created: int
    distance_covered_km: float


class ValuationResponse(BaseModel):
    market_value: int
    estimated_potential: int
    development_trajectory: str


class CareerResponse(BaseModel):
    appearances: int
    goals: int
    assists: int
    awards: list[str]
    achievements: list[str]
    clubs: list[str]
    retired: bool
