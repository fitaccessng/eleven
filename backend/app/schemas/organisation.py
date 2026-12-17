from typing import Literal

from pydantic import BaseModel, Field, model_validator


class OrganisationBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class OrganisationCreate(OrganisationBase):
    pass


class OrganisationResponse(OrganisationBase):
    id: int
    reputation: int
    level: int
    scout_credits: int
    cash_balance_usd: int = 0
    city: str | None = None
    country: str | None = None
    crest_data: str | None = None
    crest_style: str = "shield-green"

    model_config = {'from_attributes': True}


class PlayerDealCreate(BaseModel):
    player_id: int = Field(gt=0)
    deal_type: Literal["transfer", "loan"]
    amount_usd: int = Field(ge=0, le=2_000_000_000)
    loan_months: int | None = Field(default=None, ge=1, le=36)

    @model_validator(mode="after")
    def validate_loan_duration(self):
        if self.deal_type == "loan" and self.loan_months is None:
            raise ValueError("A loan offer must include its duration in months")
        if self.deal_type == "transfer" and self.loan_months is not None:
            raise ValueError("A transfer offer cannot include a loan duration")
        return self


class PlayerDealDecision(BaseModel):
    accepted: bool
