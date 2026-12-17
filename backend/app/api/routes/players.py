from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.engines.player_engine.player_images import (
    ensure_player_portrait,
    pollinations_api_configured,
    player_portrait_url,
)
from app.schemas.player_profile import PlayerProfileResponse
from app.schemas.player_scouting import PlayerScoutingResponse
from app.services.player_service import PlayerService
from app.services.player_population_service import (
    PlayerPopulationService,
    begin_portrait_generation,
    generate_missing_player_portraits,
    regenerate_player_portrait,
)
from app.services.player_engine_service import PlayerEngineService
from app.core.permissions import current_identity, require_staff_role

router = APIRouter(prefix='/players', tags=['players'])


def get_player_service(db: AsyncSession = Depends(get_db)) -> PlayerService:
    return PlayerService(db)


def get_population_service(db: AsyncSession = Depends(get_db)) -> PlayerPopulationService:
    return PlayerPopulationService(db)


def get_player_engine_service(db: AsyncSession = Depends(get_db)) -> PlayerEngineService:
    return PlayerEngineService(db)


@router.get('', response_model=list[PlayerProfileResponse])
async def list_players(
    service: PlayerService = Depends(get_player_service),
    engine_service: PlayerEngineService = Depends(get_player_engine_service),
    identity: dict = Depends(current_identity),
):
    players = await service.list_players()
    payload = []
    for player in players:
        profile = PlayerProfileResponse.model_validate(player).model_dump()
        profile["portrait_url"] = player_portrait_url(player.id)
        payload.append(profile)
    return payload


@router.post('/generate', response_model=PlayerProfileResponse, status_code=201)
async def generate_player(
    seed: int | None = Query(default=None, description='Optional explicit generation seed'),
    identity: dict = Depends(require_staff_role),
    service: PlayerService = Depends(get_player_service),
):
    if not pollinations_api_configured():
        raise HTTPException(
            status_code=503,
            detail='Configure POLLINATIONS_API_KEY on the backend host before generating player images',
        )
    return await service.generate(seed=seed)


@router.post('/portraits/generate-missing', status_code=status.HTTP_202_ACCEPTED)
async def generate_missing_portraits(
    background_tasks: BackgroundTasks,
    limit: int = Query(default=1000, ge=1, le=1000),
    identity: dict = Depends(require_staff_role),
):
    if not pollinations_api_configured():
        raise HTTPException(
            status_code=503,
            detail='Configure POLLINATIONS_API_KEY on the backend host before generating player images',
        )
    if not begin_portrait_generation("batch"):
        raise HTTPException(status_code=409, detail='A portrait generation job is already running')
    background_tasks.add_task(generate_missing_player_portraits, limit)
    return {'status': 'accepted', 'limit': limit}


@router.post('/populate', status_code=status.HTTP_202_ACCEPTED)
async def add_players(
    background_tasks: BackgroundTasks,
    count: int = Query(default=500, ge=1, le=500),
    identity: dict = Depends(require_staff_role),
    service: PlayerPopulationService = Depends(get_population_service),
):
    if not pollinations_api_configured():
        raise HTTPException(
            status_code=503,
            detail='Configure POLLINATIONS_API_KEY on the backend host before generating player images',
        )
    created = await service.add_players(count=count)
    generation_status = 'not_needed'
    if created and begin_portrait_generation("batch"):
        background_tasks.add_task(generate_missing_player_portraits, 1000)
        generation_status = 'accepted'
    elif created:
        generation_status = 'already_running'
    return {'created': created, 'portrait_generation': generation_status}


@router.get('/portraits/status')
async def portrait_generation_status(
    identity: dict = Depends(require_staff_role),
    service: PlayerPopulationService = Depends(get_population_service),
):
    return await service.portrait_generation_status()


@router.get('/mine', response_model=list[PlayerProfileResponse])
async def list_my_players(
    service: PlayerService = Depends(get_player_service),
    identity: dict = Depends(current_identity),
):
    return await service.list_players_for_organisation(identity.get("organisation_id"))


@router.post('/{player_id}/portrait/regenerate', status_code=status.HTTP_202_ACCEPTED)
async def regenerate_player_portrait_image(
    player_id: int,
    background_tasks: BackgroundTasks,
    identity: dict = Depends(current_identity),
    service: PlayerService = Depends(get_player_service),
):
    from app.core.permissions import ADMIN_ROLES
    if identity.get("role") not in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail='Administrator permission required')
    if not pollinations_api_configured():
        raise HTTPException(
            status_code=503,
            detail='Configure POLLINATIONS_API_KEY on the backend host before generating player images',
        )
    if await service.get_player(player_id) is None:
        raise HTTPException(status_code=404, detail='Player not found')
    if not begin_portrait_generation("single"):
        raise HTTPException(status_code=409, detail='A portrait generation job is already running')
    background_tasks.add_task(regenerate_player_portrait, player_id)
    return {'status': 'accepted', 'player_id': player_id}


@router.get('/{player_id}', response_model=PlayerProfileResponse)
async def get_player(
    player_id: int,
    service: PlayerService = Depends(get_player_service),
    engine_service: PlayerEngineService = Depends(get_player_engine_service),
    identity: dict = Depends(current_identity),
):
    player = await service.get_player(player_id)
    if player is None:
        raise HTTPException(status_code=404, detail='Player not found')
    profile = PlayerProfileResponse.model_validate(player).model_dump()
    try:
        profile["engine_report"] = await engine_service.engine_report(player_id)
    except ValueError as exc:
        if "missing generated attributes or potential" not in str(exc):
            raise
        profile["engine_report"] = None
    profile["engine_runs"] = await engine_service.saved_engine_runs(player_id)
    profile["portrait_url"] = player_portrait_url(player_id)
    valuation = await engine_service.valuation(player_id)
    profile["market_value_eur"] = int(valuation["market_value"])
    return profile


@router.get('/{player_id}/portrait')
async def player_portrait(player_id: int, service: PlayerService = Depends(get_player_service)):
    player = await service.get_player(player_id)
    if player is None:
        raise HTTPException(status_code=404, detail='Player not found')
    output_dir = Path(__file__).resolve().parents[4] / 'static' / 'players'
    for extension, media_type in (
        ('png', 'image/png'),
        ('jpeg', 'image/jpeg'),
        ('webp', 'image/webp'),
        ('svg', 'image/svg+xml'),
    ):
        path = output_dir / f'{player_id}.{extension}'
        if path.is_file():
            return FileResponse(path, media_type=media_type, headers={'Cache-Control': 'no-cache'})

    primary = next(
        (position.position for position in player.positions if position.is_primary),
        'CM',
    )
    ensure_player_portrait(
        output_dir,
        player.id,
        player.first_name,
        player.last_name,
        player.nationality,
        primary,
    )
    fallback_path = output_dir / f'{player_id}.svg'
    if fallback_path.is_file():
        return FileResponse(
            fallback_path,
            media_type='image/svg+xml',
            headers={'Cache-Control': 'no-cache'},
        )
    raise HTTPException(status_code=500, detail='Unable to prepare a player portrait')


@router.get('/{player_id}/scouting', response_model=PlayerScoutingResponse)
async def scout_player(player_id: int, service: PlayerService = Depends(get_player_service), identity: dict = Depends(current_identity)):
    player = await service.get_player(player_id)
    if player is None:
        raise HTTPException(status_code=404, detail='Player not found')
    return PlayerScoutingResponse.from_player(player)
