from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import current_identity, require_staff_role
from app.db.session import get_db
from app.schemas.squad import SquadPlanUpdate
from app.services.squad_service import SquadService


router = APIRouter(prefix="/squad", tags=["squad"])


@router.get("")
async def get_squad(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    try:
        return await SquadService(db).get_squad(identity.get("organisation_id"))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/plan")
async def save_squad_plan(
    request: SquadPlanUpdate,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_staff_role),
):
    try:
        return await SquadService(db).save_plan(identity.get("organisation_id"), request)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
