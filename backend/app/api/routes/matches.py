from datetime import datetime, timedelta, timezone
import math

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.permissions import current_identity
from app.db.session import get_db
from app.models import MatchFixture, MatchPlayerStat, Organisation, Player, SquadPlan
from app.schemas.match_fixture import MatchFixtureCreate, MatchFixtureResponse
from app.services.match_service import fixture_readiness, simulate_fixture

router = APIRouter(prefix="/matches", tags=["matches"])
SESSION_DURATION = timedelta(minutes=90)


def _utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _response(fixture: MatchFixture) -> MatchFixtureResponse:
    return MatchFixtureResponse(
        id=fixture.id,
        opponent_name=fixture.opponent_name,
        kickoff_at=_utc_datetime(fixture.kickoff_at),
        status=fixture.status,
        opponent_organisation_id=fixture.opponent_organisation_id,
        home_score=fixture.home_score,
        away_score=fixture.away_score,
    )


def _position(player: Player) -> str | None:
    primary = next((position for position in player.positions if position.is_primary), None)
    return primary.position if primary else (
        player.positions[0].position if player.positions else None
    )


def _prediction(home_players: list[Player], away_players: list[Player]) -> dict:
    def strength(players: list[Player]) -> float:
        if not players:
            return 50.0
        return sum(
            player.current_ability
            * ((player.development.fitness if player.development else 100) / 100)
            for player in players
        ) / len(players)

    home_strength, away_strength = strength(home_players), strength(away_players)
    difference = (home_strength - away_strength) / 100
    home_expected = max(0.2, min(3.2, 1.35 + difference * 2.5))
    away_expected = max(0.2, min(3.0, 1.1 - difference * 2.5))

    def poisson(rate: float, goals: int) -> float:
        return math.exp(-rate) * rate**goals / math.factorial(goals)

    home_win = draw = away_win = 0.0
    for home_goals in range(8):
        for away_goals in range(8):
            probability = poisson(home_expected, home_goals) * poisson(away_expected, away_goals)
            if home_goals > away_goals:
                home_win += probability
            elif home_goals == away_goals:
                draw += probability
            else:
                away_win += probability
    total = max(1e-9, home_win + draw + away_win)
    return {
        "model": "current_ability_fitness_poisson",
        "expected_home_goals": round(home_expected, 2),
        "expected_away_goals": round(away_expected, 2),
        "predicted_home_score": round(home_expected),
        "predicted_away_score": round(away_expected),
        "home_win_probability": round(home_win / total, 4),
        "draw_probability": round(draw / total, 4),
        "away_win_probability": round(away_win / total, 4),
    }


async def _organisation_id(identity: dict, db: AsyncSession) -> int:
    organisation_id = identity.get("organisation_id")
    if organisation_id is None:
        raise HTTPException(status_code=403, detail="A club is required to manage matches")
    if await db.get(Organisation, organisation_id) is None:
        raise HTTPException(status_code=404, detail="Club not found")
    return organisation_id


async def _active_match(
    db: AsyncSession,
    organisation_id: int,
    now: datetime | None = None,
) -> MatchFixture | None:
    current_time = _utc_datetime(now or datetime.now(timezone.utc))
    result = await db.execute(
        select(MatchFixture)
        .where(
            (MatchFixture.organisation_id == organisation_id)
            | (MatchFixture.opponent_organisation_id == organisation_id)
        )
        .order_by(MatchFixture.kickoff_at.desc())
    )
    return next(
        (
            fixture for fixture in result.scalars()
            if fixture.status != "completed"
            and _utc_datetime(fixture.kickoff_at) <= current_time
            < _utc_datetime(fixture.kickoff_at) + SESSION_DURATION
        ),
        None,
    )


@router.get("", response_model=list[MatchFixtureResponse])
async def list_matches(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    organisation_id = await _organisation_id(identity, db)
    result = await db.execute(
        select(MatchFixture)
        .where(
            (MatchFixture.organisation_id == organisation_id)
            | (MatchFixture.opponent_organisation_id == organisation_id)
        )
        .order_by(MatchFixture.kickoff_at)
    )
    return [_response(fixture) for fixture in result.scalars()]


@router.get("/session")
async def match_session(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    organisation_id = await _organisation_id(identity, db)
    now = datetime.now(timezone.utc)
    live = await _active_match(db, organisation_id, now)
    result = await db.execute(
        select(MatchFixture)
        .where(
            ((MatchFixture.organisation_id == organisation_id)
             | (MatchFixture.opponent_organisation_id == organisation_id)),
            MatchFixture.kickoff_at >= now.replace(tzinfo=None),
        )
        .order_by(MatchFixture.kickoff_at)
    )
    upcoming_fixtures = list(result.scalars().all())
    recent_fixtures = list(
        (
            await db.execute(
                select(MatchFixture)
                .where(
                    ((MatchFixture.organisation_id == organisation_id)
                     | (MatchFixture.opponent_organisation_id == organisation_id)),
                    MatchFixture.status == "completed",
                )
                .order_by(MatchFixture.kickoff_at.desc(), MatchFixture.id.desc())
                .limit(5)
            )
        ).scalars().all()
    )
    fixtures = upcoming_fixtures + recent_fixtures
    club_ids = {
        club_id
        for fixture in fixtures
        for club_id in (fixture.organisation_id, fixture.opponent_organisation_id)
        if club_id is not None
    }
    clubs_by_id = {
        club.id: club.name
        for club in (
            await db.execute(select(Organisation).where(Organisation.id.in_(club_ids)))
        ).scalars()
    } if club_ids else {}

    def summary(fixture: MatchFixture, include_details: bool = False) -> dict:
        is_home = fixture.organisation_id == organisation_id
        home_name = clubs_by_id.get(fixture.organisation_id, "Unknown Club")
        away_name = clubs_by_id.get(fixture.opponent_organisation_id, fixture.opponent_name)
        response = _response(fixture).model_dump(mode="json")
        response.update({
            "home_name": home_name,
            "away_name": away_name,
            "home_club": home_name,
            "away_club": away_name,
            "is_home": is_home,
            "match_summary": {
                "score": (
                    f"{fixture.home_score}-{fixture.away_score}"
                    if fixture.home_score is not None and fixture.away_score is not None
                    else None
                ),
                "result": (
                    "draw" if fixture.home_score == fixture.away_score
                    else "home" if fixture.home_score > fixture.away_score
                    else "away"
                ) if fixture.home_score is not None and fixture.away_score is not None else None,
            },
        })
        if include_details:
            response["events"] = fixture.events or []
            response["team_stats"] = fixture.team_stats
        return response

    upcoming = [summary(fixture) for fixture in upcoming_fixtures]
    recent = [summary(fixture, include_details=True) for fixture in recent_fixtures]
    if recent_fixtures:
        stats_result = await db.execute(
            select(MatchPlayerStat, Player)
            .join(Player, Player.id == MatchPlayerStat.player_id)
            .where(MatchPlayerStat.fixture_id.in_([fixture.id for fixture in recent_fixtures]))
            .order_by(MatchPlayerStat.fixture_id, MatchPlayerStat.organisation_id, Player.id)
        )
        stats_by_fixture: dict[int, list[dict]] = {}
        for stat, player in stats_result.all():
            stats_by_fixture.setdefault(stat.fixture_id, []).append({
                "player_id": player.id,
                "player_name": f"{player.first_name} {player.last_name}",
                "organisation_id": stat.organisation_id,
                "minutes": stat.minutes,
                "goals": stat.goals,
                "assists": stat.assists,
                "rating": stat.rating,
                "details": stat.details,
            })
        for item, fixture in zip(recent, recent_fixtures):
            item["player_stats"] = stats_by_fixture.get(fixture.id, [])
    return {
        "organisation_name": (
            await db.get(Organisation, organisation_id)
        ).name,
        "live_match": None if live is None else _response(live),
        "scheduling_allowed": live is None,
        "session_ends_at": (
            None
            if live is None
            else (_utc_datetime(live.kickoff_at) + SESSION_DURATION).isoformat()
        ),
        "upcoming_matches": upcoming,
        "recent_results": recent,
    }


@router.post("", response_model=MatchFixtureResponse, status_code=status.HTTP_201_CREATED)
async def schedule_match(
    request: MatchFixtureCreate,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    organisation_id = await _organisation_id(identity, db)
    kickoff_at = request.kickoff_at
    if kickoff_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Kickoff time must be in the future")
    if await _active_match(db, organisation_id) is not None:
        raise HTTPException(
            status_code=409,
            detail="Match scheduling is locked while a match session is live",
        )

    fixture = MatchFixture(
        organisation_id=organisation_id,
        opponent_name=request.opponent_name,
        kickoff_at=kickoff_at.replace(tzinfo=None),
        status="scheduled",
    )
    db.add(fixture)
    await db.commit()
    await db.refresh(fixture)
    return _response(fixture)


@router.get("/{fixture_id}")
@router.get("/{fixture_id}/centre")
async def match_centre(
    fixture_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    organisation_id = await _organisation_id(identity, db)
    fixture = await db.get(MatchFixture, fixture_id)
    if fixture is None:
        raise HTTPException(status_code=404, detail="Match not found")
    if organisation_id not in {fixture.organisation_id, fixture.opponent_organisation_id}:
        raise HTTPException(status_code=403, detail="This match does not belong to your club")
    now = datetime.now(timezone.utc)
    if fixture.status != "completed" and _utc_datetime(fixture.kickoff_at) <= now:
        await simulate_fixture(db, fixture.id)
        await db.commit()
        await db.refresh(fixture)
    rows = (
        await db.execute(
            select(MatchPlayerStat, Player)
            .join(Player, Player.id == MatchPlayerStat.player_id)
            .options(selectinload(Player.positions))
            .where(MatchPlayerStat.fixture_id == fixture.id)
            .order_by(MatchPlayerStat.organisation_id, Player.id)
        )
    ).all()
    home = await db.get(Organisation, fixture.organisation_id)
    away = (
        await db.get(Organisation, fixture.opponent_organisation_id)
        if fixture.opponent_organisation_id else None
    )
    club_ids = [fixture.organisation_id]
    if fixture.opponent_organisation_id is not None:
        club_ids.append(fixture.opponent_organisation_id)
    rosters = {
        club_id: list(
            (
                await db.execute(
                    select(Player)
                    .options(
                        selectinload(Player.positions),
                        selectinload(Player.development),
                    )
                    .where(Player.organisation_id == club_id)
                    .order_by(Player.current_ability.desc(), Player.id)
                )
            ).scalars().all()
        )
        for club_id in club_ids
    }
    plans = {
        plan.organisation_id: plan
        for plan in (
            await db.execute(
                select(SquadPlan).where(SquadPlan.organisation_id.in_(club_ids))
            )
        ).scalars()
    }
    player_by_id = {
        player.id: player
        for roster in rosters.values()
        for player in roster
    }
    lineups = {}
    active_players: dict[int, list[Player]] = {}
    for club_id in club_ids:
        plan = plans.get(club_id)
        roster = rosters[club_id]
        roster_by_id = {player.id: player for player in roster}
        starting_ids = plan.starting_player_ids if plan and plan.starting_player_ids else [
            player.id for player in roster[:11]
        ]
        substitute_ids = plan.substitute_player_ids if plan else [
            player.id for player in roster if player.id not in starting_ids
        ][:7]

        def lineup_player(player_id: int) -> dict | None:
            player = roster_by_id.get(player_id)
            if player is None:
                return None
            development = player.development
            available = not development or (
                development.injury_days_remaining <= 0 and development.return_to_match
            )
            return {
                "player_id": player.id,
                "name": f"{player.first_name} {player.last_name}",
                "player_name": f"{player.first_name} {player.last_name}",
                "position": _position(player),
                "current_ability": player.current_ability,
                "fitness": development.fitness if development else 100,
                "available": available,
            }

        starters = [
            item for player_id in starting_ids
            if (item := lineup_player(player_id)) is not None
        ]
        substitutes = [
            item for player_id in substitute_ids
            if player_id not in starting_ids
            and (item := lineup_player(player_id)) is not None
        ]
        active_players[club_id] = [
            roster_by_id[player_id]
            for player_id in starting_ids
            if player_id in roster_by_id
            and (
                not roster_by_id[player_id].development
                or (
                    roster_by_id[player_id].development.injury_days_remaining <= 0
                    and roster_by_id[player_id].development.return_to_match
                )
            )
        ][:11]
        lineups[str(club_id)] = {
            "club_id": club_id,
            "club_name": (
                home.name if club_id == fixture.organisation_id
                else away.name if away else fixture.opponent_name
            ),
            "formation": plan.formation if plan else None,
            "tactic": plan.tactic if plan else None,
            "starting": starters,
            "substitutes": substitutes,
        }

    readiness = await fixture_readiness(db, fixture)
    prediction = (
        _prediction(
            active_players.get(fixture.organisation_id, []),
            active_players.get(fixture.opponent_organisation_id, [])
            if fixture.opponent_organisation_id is not None else [],
        )
        if fixture.status != "completed" else None
    )
    lineups_by_club = lineups
    lineups = {
        "home": lineups_by_club.get(str(fixture.organisation_id)),
        "away": (
            lineups_by_club.get(str(fixture.opponent_organisation_id))
            if fixture.opponent_organisation_id is not None else None
        ),
        "by_club": lineups_by_club,
    }
    player_stats = []
    for stat, player in rows:
        team_name = (
            home.name if stat.organisation_id == fixture.organisation_id
            else away.name if away else fixture.opponent_name
        )
        player_stats.append({
            "player_id": stat.player_id,
            "player_name": f"{player.first_name} {player.last_name}",
            "team_name": team_name,
            "organisation_id": stat.organisation_id,
            "position": _position(player),
            "minutes": stat.minutes,
            "rating": stat.rating,
            "goals": stat.goals,
            "assists": stat.assists,
            "details": stat.details,
        })

    event_report = []
    for event in fixture.events or []:
        player = player_by_id.get(event.get("player_id"))
        assist_player = player_by_id.get(event.get("assist_player_id"))
        team_name = (
            home.name if event.get("club_id") == fixture.organisation_id
            else away.name if away else fixture.opponent_name
        )
        player_name = (
            f"{player.first_name} {player.last_name}" if player else None
        )
        event_type = event.get("type", "event")
        description = (
            f"Goal by {player_name}"
            if event_type == "goal" and player_name
            else event_type.replace("_", " ").capitalize()
        )
        if assist_player:
            description += f" (assist: {assist_player.first_name} {assist_player.last_name})"
        event_report.append({
            **event,
            "minute": event.get("minute"),
            "type": event_type,
            "description": description,
            "player_name": player_name,
            "assist_player_name": (
                f"{assist_player.first_name} {assist_player.last_name}"
                if assist_player else None
            ),
            "team_name": team_name,
        })
    match_report = {
        "events": event_report,
        "player_stats": player_stats,
    }
    return {
        **_response(fixture).model_dump(mode="json"),
        "home_club": home.name if home else None,
        "away_club": away.name if away else fixture.opponent_name,
        "home_club_name": home.name if home else None,
        "away_club_name": away.name if away else fixture.opponent_name,
        "readiness": readiness,
        "lineups": lineups,
        "preparation": {
            "ready": readiness["ready"],
            "clubs": readiness["clubs"],
            "lineups": lineups,
        },
        "prediction": prediction,
        "pre_match_prediction": prediction,
        "events": fixture.events or [],
        "team_stats": fixture.team_stats,
        "player_stats": player_stats,
        "match_report": match_report,
    }
