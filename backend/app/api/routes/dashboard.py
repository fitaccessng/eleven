from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.permissions import current_identity
from app.db.session import get_db
from app.models import MatchFixture, Organisation, Player, PlayerPosition, PlayerPotential
from app.engines.player_engine.player_images import player_portrait_url

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("")
async def dashboard_summary(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    organisation_id = identity.get("organisation_id")
    organisation = None
    if organisation_id is not None:
        organisation = await db.get(Organisation, organisation_id)
        next_match = await db.scalar(
            select(MatchFixture)
            .where(
                ((MatchFixture.organisation_id == organisation_id)
                 | (MatchFixture.opponent_organisation_id == organisation_id)),
                MatchFixture.status.in_(("scheduled", "ready")),
                MatchFixture.kickoff_at > datetime.now(timezone.utc).replace(tzinfo=None),
            )
            .order_by(MatchFixture.kickoff_at)
            .limit(1)
        )
    else:
        next_match = None

    total_players = await db.scalar(select(func.count()).select_from(Player)) or 0
    owned_players = 0
    if organisation_id is not None:
        owned_players = await db.scalar(
            select(func.count()).select_from(Player).where(Player.organisation_id == organisation_id)
        ) or 0

    position_query = await db.execute(
        select(PlayerPosition.position, func.count(PlayerPosition.id))
        .join(Player, Player.id == PlayerPosition.player_id)
        .group_by(PlayerPosition.position)
        .order_by(PlayerPosition.position)
    )
    position_counts = [{"position": position, "count": count} for position, count in position_query]

    prospects_result = await db.execute(
        select(Player, PlayerPotential.estimated_potential)
        .join(PlayerPotential, PlayerPotential.player_id == Player.id)
        .options(selectinload(Player.positions))
        .order_by(desc(PlayerPotential.estimated_potential), desc(Player.current_ability), Player.id)
        .limit(6)
    )
    prospects = []
    for player, estimate in prospects_result:
        primary = next((position.position for position in player.positions if position.is_primary), "CM")
        prospects.append({
            "id": player.id,
            "name": f"{player.first_name} {player.last_name}",
            "age": player.age,
            "nationality": player.nationality,
            "position": primary,
            "current_ability": player.current_ability,
            "estimated_potential": estimate,
            "portrait_url": player_portrait_url(player.id),
        })

    ages = await db.execute(
        select(Player.age, func.count(Player.id)).group_by(Player.age).order_by(Player.age)
    )
    age_distribution = [{"age": age, "count": count} for age, count in ages]

    return {
        "club": None if organisation is None else {
            "id": organisation.id,
            "name": organisation.name,
            "level": organisation.level,
            "reputation": organisation.reputation,
            "scout_credits": organisation.scout_credits,
            "city": organisation.city,
            "country": organisation.country,
            "crest_data": organisation.crest_data,
            "crest_style": organisation.crest_style,
        },
        "next_match": None if next_match is None else {
            "id": next_match.id,
            "opponent_name": (
                next_match.opponent_name
                if next_match.organisation_id == organisation_id
                else (await db.get(Organisation, next_match.organisation_id)).name
            ),
            "is_home": next_match.organisation_id == organisation_id,
            "status": next_match.status,
            "kickoff_at": (
                next_match.kickoff_at.replace(tzinfo=timezone.utc)
                if next_match.kickoff_at.tzinfo is None else next_match.kickoff_at
            ),
        },
        "talent_pool_size": total_players,
        "squad_size": owned_players,
        "position_counts": position_counts,
        "age_distribution": age_distribution,
        "top_prospects": prospects,
    }
