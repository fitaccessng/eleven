from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import current_identity
from app.db.session import get_db
from app.schemas.auth import (
    AuthIdentityResponse,
    AuthResponse,
    LoginRequest,
    PasswordResetCompleteRequest,
    PasswordResetRequest,
    PasswordResetResponse,
    AdminBootstrapRequest,
    RegisterRequest,
)
from app.services.auth_service import AccountAlreadyExistsError, AuthService, InvalidCrestError
from app.models import AuthSession, User
from sqlalchemy import delete, select

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=AuthResponse, status_code=201)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    try:
        _, token = await AuthService(db).register(
            request.email,
            request.password,
            request.club_name,
            request.city,
            request.country,
            request.crest_style,
            request.crest_data,
            request.preferred_currency,
        )
        return AuthResponse(access_token=token)
    except AccountAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except InvalidCrestError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/admin/bootstrap", response_model=AuthResponse, status_code=201)
async def bootstrap_admin(request: AdminBootstrapRequest, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    from app.core.config import settings
    from app.models import User, Organisation

    if not settings.admin_bootstrap_token or request.bootstrap_token != settings.admin_bootstrap_token:
        raise HTTPException(status_code=403, detail="Invalid admin bootstrap token")
    existing_admin = await db.scalar(select(User).where(User.role.in_({"admin", "super_admin"})).limit(1))
    if existing_admin:
        raise HTTPException(status_code=409, detail="An administrator already exists")
    existing = await db.scalar(select(User).where(User.email == request.email.lower()))
    if existing:
        raise HTTPException(status_code=409, detail="An account already exists for this email")

    organisation = Organisation(
        name="ELEVENQUEST Administration",
        reputation=100,
        level=1,
        scout_credits=0,
        cash_balance_usd=5_000_000,
        city=None,
        country=None,
        crest_style="gold-star",
        crest_data=None,
    )
    db.add(organisation)
    await db.flush()
    admin = User(
        subject=request.email.lower(),
        email=request.email.lower(),
        role="super_admin",
        organisation_id=organisation.id,
        password_hash=AuthService(db).hash_password(request.password),
        preferred_currency="USD",
    )
    db.add(admin)
    await db.flush()
    token = await AuthService(db)._create_session(admin)
    await db.commit()
    return AuthResponse(access_token=token)


@router.post("/admin/login", response_model=AuthResponse)
async def admin_login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    try:
        user, token = await AuthService(db).login(request.email, request.password)
        if user.role not in {"admin", "super_admin", "game_admin", "finance_admin", "support_admin", "technical_admin"}:
            raise HTTPException(status_code=403, detail="This account is not authorised for the admin dashboard")
        return AuthResponse(access_token=token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid email or password")


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    try:
        _, token = await AuthService(db).login(request.email, request.password)
        return AuthResponse(access_token=token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid email or password")


@router.post("/password-reset/request", response_model=PasswordResetResponse)
async def request_password_reset(request: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    try:
        token = await AuthService(db).request_password_reset(request.email)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return PasswordResetResponse(
        message="If the account exists, password reset instructions have been sent.",
        reset_token=token,
    )


@router.post("/password-reset/complete", status_code=204)
async def complete_password_reset(request: PasswordResetCompleteRequest, db: AsyncSession = Depends(get_db)):
    updated = await AuthService(db).reset_password(request.email, request.token, request.new_password)
    if not updated:
        raise HTTPException(status_code=400, detail="The reset link is invalid or expired")
    return None


@router.post("/logout", status_code=204)
async def logout(db: AsyncSession = Depends(get_db), identity: dict = Depends(current_identity)):
    user = await db.scalar(select(User).where(User.subject == identity["subject"]))
    if user:
        await db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        await db.commit()
    return None


@router.post("/logout-all", status_code=204)
async def logout_all(db: AsyncSession = Depends(get_db), identity: dict = Depends(current_identity)):
    user = await db.scalar(select(User).where(User.subject == identity["subject"]))
    if user:
        await db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        await db.commit()
    return None


@router.get("/currencies")
async def currencies(identity: dict = Depends(current_identity)):
    from app.services.currency_service import SUPPORTED_CURRENCIES, currency_service
    return {
        "base_currency": "USD",
        "preferred_currency": identity.get("preferred_currency", "USD"),
        "currencies": [
            {
                "code": code,
                "symbol": details["symbol"],
                "decimals": details["decimals"],
            }
            for code, details in SUPPORTED_CURRENCIES.items()
        ],
        "rates": currency_service.status(),
    }


@router.put("/currency")
async def update_currency(
    request: dict,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    from app.models import User
    currency = str(request.get("currency", "USD")).upper()
    if currency not in {"USD", "EUR", "GBP", "NGN", "ZAR", "CAD", "AUD", "JPY", "CNY", "SGD"}:
        raise HTTPException(status_code=422, detail="Unsupported currency")
    user = await db.scalar(select(User).where(User.subject == identity["subject"]))
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.preferred_currency = currency
    await db.commit()
    return {"preferred_currency": currency, "base_currency": "USD"}


@router.get("/rates")
async def exchange_rates(identity: dict = Depends(current_identity)):
    from app.services.currency_service import currency_service
    rates = currency_service.get_rates()
    return {
        "base_currency": "USD",
        "preferred_currency": identity.get("preferred_currency", "USD"),
        "rates": rates,
        "status": currency_service.status(),
    }


@router.post("/convert")
async def convert_amount(
    request: dict,
    identity: dict = Depends(current_identity),
):
    from app.services.currency_service import currency_service
    currency_service.get_rates()
    amount_usd = float(request.get("amount_usd", 0))
    if amount_usd < 0:
        raise HTTPException(status_code=422, detail="Amount cannot be negative")
    currency = str(request.get("currency", identity.get("preferred_currency", "USD"))).upper()
    return currency_service.convert_usd(amount_usd, currency)


@router.get("/me", response_model=AuthIdentityResponse)
async def me(identity: dict = Depends(current_identity)):
    return identity
