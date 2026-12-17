from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.auth_service import AuthService

security = HTTPBearer(auto_error=False)


async def current_identity(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")
    if settings.app_environment == "development" and credentials.credentials == settings.dev_api_token:
        return {"subject": "development-user", "role": "admin", "organisation_id": None}
    async with SessionLocal() as db:
        identity = await AuthService(db).identity_for_token(credentials.credentials)
    if identity:
        return identity
    raise HTTPException(status_code=401, detail="Invalid authentication token")


ADMIN_ROLES = {
    "admin",
    "super_admin",
    "game_admin",
    "finance_admin",
    "support_admin",
    "technical_admin",
}


ADMIN_ROLES = {"admin", "super_admin", "game_admin", "finance_admin", "support_admin", "technical_admin"}


def require_staff_role(identity: dict = Depends(current_identity)) -> dict:
    if identity["role"] not in {"staff", "scout", "admin", *ADMIN_ROLES}:
        raise HTTPException(status_code=403, detail="Staff permission required")
    return identity


def require_admin_role(identity: dict = Depends(current_identity)) -> dict:
    if identity.get("role") not in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Administrator permission required")
    return identity
