from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
    club_name: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=100)
    country: str = Field(min_length=2, max_length=100)
    crest_style: str = Field(default="shield-green", pattern=r"^(shield-green|round-blue|classic-red|gold-star)$")
    crest_data: str | None = Field(default=None, max_length=350_000)
    preferred_currency: str = Field(default="USD", pattern=r"^(USD|EUR|GBP|NGN|ZAR|CAD|AUD|JPY|CNY|SGD)$")


class AdminBootstrapRequest(BaseModel):
    bootstrap_token: str = Field(min_length=8, max_length=256)
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str


class PasswordResetRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PasswordResetCompleteRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordResetResponse(BaseModel):
    message: str
    reset_token: str | None = None


class AuthIdentityResponse(BaseModel):
    subject: str
    role: str
    organisation_id: int | None
    email: str | None = None
    preferred_currency: str = "USD"
