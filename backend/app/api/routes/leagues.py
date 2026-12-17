from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.permissions import current_identity
from app.db.session import get_db
from app.models import League, LeagueParticipant, MatchFixture, Organisation, Player
from app.services.league_service import build_league_table


router = APIRouter(prefix="/leagues", tags=["leagues"])


async def _city_league(db: AsyncSession, identity: dict) -> dict:
    organisation_id = identity.get("organisation_id")
    if organisation_id is None:
        raise HTTPException(status_code=403, detail="A club is required to view its city league")
    current = await db.get(Organisation, organisation_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Club not found")
    if not current.city or not current.country:
        return {
            "league_name": None,
            "city": current.city,
            "country": current.country,
            "current_club_id": current.id,
            "clubs": [],
        }

    active_league = await db.scalar(
        select(League)
        .join(LeagueParticipant, LeagueParticipant.league_id == League.id)
        .where(
            LeagueParticipant.organisation_id == current.id,
            func.lower(func.trim(League.city)) == current.city.strip().lower(),
            func.lower(func.trim(League.country)) == current.country.strip().lower(),
            League.status == "active",
        )
        .order_by(League.created_at.desc(), League.id.desc())
        .limit(1)
    )
    if active_league is None:
        return {
            "league_name": None,
            "city": current.city,
            "country": current.country,
            "current_club_id": current.id,
            "clubs": [],
        }

    participant_ids = list((await db.execute(
        select(LeagueParticipant.organisation_id).where(
            LeagueParticipant.league_id == active_league.id
        ).order_by(LeagueParticipant.organisation_id)
    )).scalars().all())
    clubs_result = await db.execute(
        select(Organisation)
        .where(Organisation.id.in_(participant_ids))
        .order_by(Organisation.id)
    )
    clubs = list(clubs_result.scalars().all())
    public_clubs = []
    for club in clubs:
        players_result = await db.execute(
            select(Player)
            .options(selectinload(Player.positions))
            .where(Player.organisation_id == club.id)
            .order_by(Player.current_ability.desc(), Player.id)
        )
        players = list(players_result.scalars().all())
        public_clubs.append({
            "id": club.id,
            "name": club.name,
            "city": club.city,
            "country": club.country,
            "level": club.level,
            "reputation": club.reputation,
            "crest_style": club.crest_style,
            "crest_data": club.crest_data,
            "player_count": len(players),
            "is_current_club": club.id == current.id,
            "players": [
                {
                    "id": player.id,
                    "first_name": player.first_name,
                    "last_name": player.last_name,
                    "age": player.age,
                    "nationality": player.nationality,
                    "current_ability": player.current_ability,
                    "positions": [
                        {
                            "position": position.position,
                            "is_primary": position.is_primary,
                        }
                        for position in player.positions
                    ],
                    "portrait_url": player.portrait_url,
                }
                for player in players
            ],
        })

    public_clubs.sort(
        key=lambda club: (
            -club["reputation"],
            -club["level"],
            -club["player_count"],
            club["name"].casefold(),
        )
    )
    for position, club in enumerate(public_clubs, start=1):
        club["position"] = position

    return {
        "league_name": active_league.name,
        "city": current.city,
        "country": current.country,
        "current_club_id": current.id,
        "season": active_league.season,
        "clubs": public_clubs,
    }


@router.get("/city")
async def city_league(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    return await _city_league(db, identity)


@router.get("/city/table")
async def city_league_table(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    league = await _city_league(db, identity)
    if not league["city"] or not league["country"] or not league["clubs"]:
        return {
            "league_name": league["league_name"],
            "city": league["city"],
            "country": league["country"],
            "current_club_id": league["current_club_id"],
            "standings_basis": "match_results",
            "clubs": [],
        }

    active_league = await db.scalar(
        select(League)
        .join(LeagueParticipant, LeagueParticipant.league_id == League.id)
        .where(
            LeagueParticipant.organisation_id == league["current_club_id"],
            func.lower(func.trim(League.city)) == league["city"].strip().lower(),
            func.lower(func.trim(League.country)) == league["country"].strip().lower(),
            League.status == "active",
        )
        .order_by(League.created_at.desc(), League.id.desc())
        .limit(1)
    )
    if active_league is None:
        return {
            "league_name": None,
            "city": league["city"],
            "country": league["country"],
            "current_club_id": league["current_club_id"],
            "season": None,
            "standings_basis": "match_results",
            "clubs": [],
        }
    participant_ids = list((await db.execute(
        select(LeagueParticipant.organisation_id).where(
            LeagueParticipant.league_id == active_league.id
        ).order_by(LeagueParticipant.organisation_id)
    )).scalars().all())
    organisation_ids = participant_ids
    organisations = list(
        (
            await db.execute(
                select(Organisation).where(Organisation.id.in_(organisation_ids))
            )
        ).scalars().all()
    )
    fixture_query = select(MatchFixture).where(
        MatchFixture.status == "completed",
        (MatchFixture.organisation_id.in_(organisation_ids)
         | MatchFixture.opponent_organisation_id.in_(organisation_ids)),
    )
    fixture_query = fixture_query.where(MatchFixture.league_id == active_league.id)
    fixtures = list((await db.execute(fixture_query)).scalars().all())
    statistics = {
        row["club_id"]: row for row in build_league_table(organisations, fixtures)
    }
    clubs_by_id = {club["id"]: club for club in league["clubs"]}
    return {
        "league_name": active_league.name,
        "city": league["city"],
        "country": league["country"],
        "current_club_id": league["current_club_id"],
        "season": active_league.season,
        "standings_basis": "match_results",
        "clubs": [
            {
                **clubs_by_id[row["club_id"]],
                **row,
            }
            for row in statistics.values()
        ],
    }
