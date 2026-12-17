from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import current_identity, require_admin_role
from app.db.session import get_db
from app.schemas.player_profile import PlayerProfileResponse
from app.schemas.scouting import ScoutingWindowCreate
from app.services.scouting_service import (
    PlayerUnavailableError,
    ScoutingPeriodClosedError,
    ScoutingService,
)


router = APIRouter(prefix="/scouting", tags=["scouting"])


def get_scouting_service(db: AsyncSession = Depends(get_db)) -> ScoutingService:
    return ScoutingService(db)


@router.get("/window")
async def scouting_window(
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(current_identity),
):
    return await service.window_status()


@router.get("/players", response_model=list[PlayerProfileResponse])
async def available_players(
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(current_identity),
):
    try:
        return await service.available_players()
    except ScoutingPeriodClosedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/watchlist", response_model=list[PlayerProfileResponse])
async def scouting_watchlist(
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(current_identity),
):
    return await service.watchlist(identity["subject"])


@router.post(
    "/watchlist/{player_id}",
    response_model=PlayerProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_player_to_watchlist(
    player_id: int,
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(current_identity),
):
    try:
        return await service.add_to_watchlist(identity["subject"], player_id)
    except ScoutingPeriodClosedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PlayerUnavailableError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/watchlist/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_player_from_watchlist(
    player_id: int,
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(current_identity),
):
    await service.remove_from_watchlist(identity["subject"], player_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/windows")
async def upcoming_scouting_windows(
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(require_admin_role),
):
    return await service.list_upcoming_windows()


@router.post("/windows", status_code=status.HTTP_201_CREATED)
async def create_scouting_window(
    request: ScoutingWindowCreate,
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(require_admin_role),
):
    try:
        return await service.create_window(request, identity["subject"])
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.delete("/windows/{window_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scouting_window(
    window_id: int,
    service: ScoutingService = Depends(get_scouting_service),
    identity: dict = Depends(require_admin_role),
):
    try:
        await service.delete_window(window_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
