import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import require_staff_role
from app.db.session import get_db
from app.schemas.player_engine import (
    CareerResponse, DevelopmentRequest, DevelopmentResponse,
    MatchPerformanceRequest, MatchPerformanceResponse, TrainingRequest,
    ValuationResponse,
)
from app.services.player_engine_service import PlayerEngineService
from app.engines.player_engine.match_engine_integration import MatchEnginePlayerIntegration
from app.engines.player_engine.performance import MatchContext
from app.schemas.match_integration import MatchLineupRequest

router = APIRouter(prefix="/players", tags=["player-engine"])


def get_service(db: AsyncSession = Depends(get_db)) -> PlayerEngineService:
    return PlayerEngineService(db)


@router.post("/match/lineup/performance")
async def calculate_lineup_performance(request: MatchLineupRequest,
                                       identity: dict = Depends(require_staff_role),
                                       db: AsyncSession = Depends(get_db)):
    service = PlayerEngineService(db)
    lineup = []
    for submitted in request.players:
        player = await service._player(submitted.player_id)
        if player is None:
            raise HTTPException(404, f"Player {submitted.player_id} not found")
        if not await service.ensure_can_access(player, identity):
            raise HTTPException(403, "Player is outside your organisation")
        state = await service._ensure_state(player)
        attributes = {key: getattr(player.attributes, key) for key in (
            "passing", "shooting", "dribbling", "defending", "physicality", "pace",
            "stamina", "strength", "vision", "composure", "first_touch", "heading",
            "goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes",
        )}
        lineup.append({
            "player_id": player.id,
            "attributes": attributes,
            "position": submitted.position,
            "fitness": state.fitness,
            "morale": state.morale,
            "form": state.form,
            "minutes": submitted.minutes,
        })
    context = MatchContext(
        tactical_bonus=sum(p.tactical_bonus for p in request.players) // max(1, len(request.players)),
        opponent_strength=request.opponent_strength,
        team_chemistry=request.team_chemistry,
        match_conditions=request.match_conditions,
    )
    return MatchEnginePlayerIntegration().calculate_lineup_performance(lineup, context, request.seed)


@router.post("/{player_id}/development", response_model=DevelopmentResponse)
async def develop_player(player_id: int, request: DevelopmentRequest,
                         role: str = Depends(require_staff_role),
                         service: PlayerEngineService = Depends(get_service)):
    data = await service.develop(player_id, request)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.post("/{player_id}/training", response_model=DevelopmentResponse)
async def train_player(player_id: int, request: TrainingRequest,
                       role: str = Depends(require_staff_role),
                       service: PlayerEngineService = Depends(get_service)):
    data = await service.train(player_id, request)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.get("/{player_id}/fitness", response_model=DevelopmentResponse)
async def get_fitness(player_id: int, service: PlayerEngineService = Depends(get_service)):
    data = await service.development(player_id)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.post("/{player_id}/injury/evaluate")
async def evaluate_injury(player_id: int, minutes_load: int = Query(90, ge=0, le=300),
                          seed: int | None = None, role: str = Depends(require_staff_role),
                          service: PlayerEngineService = Depends(get_service)):
    data = await service.evaluate_injury(player_id, minutes_load, seed)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.post("/{player_id}/recovery", response_model=DevelopmentResponse)
async def recover_player(player_id: int, days: int = Query(1, ge=1, le=30),
                         medical_quality: int = Query(50, ge=0, le=100),
                         role: str = Depends(require_staff_role),
                         service: PlayerEngineService = Depends(get_service)):
    data = await service.recover(player_id, days, medical_quality)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.post("/{player_id}/performance", response_model=MatchPerformanceResponse)
async def record_performance(player_id: int, request: MatchPerformanceRequest,
                             role: str = Depends(require_staff_role),
                             service: PlayerEngineService = Depends(get_service)):
    data = await service.record_performance(player_id, request)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.get("/{player_id}/performance/history")
async def performance_history(player_id: int, service: PlayerEngineService = Depends(get_service)):
    player = await service._player(player_id)
    if player is None:
        raise HTTPException(404, "Player not found")
    records = [json.loads(record.payload) for record in player.history if record.category == "performance"]
    return records


@router.get("/{player_id}/valuation", response_model=ValuationResponse)
async def player_valuation(player_id: int, service: PlayerEngineService = Depends(get_service)):
    data = await service.valuation(player_id)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.get("/{player_id}/engine")
async def get_player_engine_report(
    player_id: int,
    service: PlayerEngineService = Depends(get_service),
):
    report = await service.engine_report(player_id)
    if report is None:
        raise HTTPException(404, "Player not found")
    return report


@router.post("/{player_id}/engine/run-all")
async def run_all_player_engines(
    player_id: int,
    role: str = Depends(require_staff_role),
    service: PlayerEngineService = Depends(get_service),
):
    from datetime import datetime, timezone
    from sqlalchemy import delete
    from app.models import PlayerHistory

    player = await service._player(player_id)
    if player is None:
        raise HTTPException(404, "Player not found")

    await service.db.execute(
        delete(PlayerHistory).where(
            PlayerHistory.player_id == player_id,
            PlayerHistory.category == "engine_report",
        )
    )
    await service.db.commit()
    report = await service.engine_report(player_id)
    service.db.add(
        PlayerHistory(
            player_id=player_id,
            category="engine_run",
            payload=json.dumps({
                "engine": "run_all",
                "output": report,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }),
        )
    )
    await service.db.commit()
    return {"player_id": player_id, "saved": True, "report": report}


@router.get("/{player_id}/career", response_model=CareerResponse)
async def player_career(player_id: int, service: PlayerEngineService = Depends(get_service)):
    data = await service.career(player_id)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data


@router.post("/{player_id}/retire", response_model=CareerResponse)
async def retire_player(player_id: int, role: str = Depends(require_staff_role),
                       service: PlayerEngineService = Depends(get_service)):
    data = await service.retire(player_id)
    if data is None:
        raise HTTPException(404, "Player not found")
    return data
