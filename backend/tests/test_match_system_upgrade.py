import asyncio
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes.system import admin_seasons, create_admin_league
from app.api.routes.matches import match_centre
from app.models import (
    Base,
    League,
    LeagueParticipant,
    MatchFixture,
    MatchPlayerStat,
    Organisation,
    Player,
    PlayerCareer,
)
from app.services.league_service import build_league_table
from app.services.match_service import simulate_fixture


def test_league_creation_requires_exactly_25_valid_city_clubs():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        try:
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory() as db:
                clubs = [
                    Organisation(name=f"Club {i}", city="Metro", country="Example")
                    for i in range(25)
                ]
                db.add_all(clubs)
                await db.commit()
                for club in clubs:
                    await db.refresh(club)
                payload = {
                    "name": "Metro League",
                    "city": "Metro",
                    "country": "Example",
                    "organisation_ids": [club.id for club in clubs[:24]],
                }
                with pytest.raises(HTTPException) as error:
                    await create_admin_league(payload, db, {"subject": "admin"})
                assert error.value.status_code == 422
                payload["organisation_ids"] = [club.id for club in clubs]
                clubs[0].city = "Other City"
                await db.commit()
                with pytest.raises(HTTPException) as error:
                    await create_admin_league(payload, db, {"subject": "admin"})
                assert error.value.status_code == 422
                payload["organisation_ids"][0] = 99999
                payload["name"] = "Second Metro League"
                with pytest.raises(HTTPException) as error:
                    await create_admin_league(payload, db, {"subject": "admin"})
                assert error.value.status_code == 422
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_fixture_simulation_is_deterministic_and_idempotent():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        try:
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory() as db:
                home = Organisation(name="Home", city="Metro", country="Example")
                away = Organisation(name="Away", city="Metro", country="Example")
                db.add_all([home, away])
                await db.flush()
                players = []
                for club in (home, away):
                    players.append(
                        Player(
                            first_name="Test",
                            last_name=club.name,
                            age=20,
                            nationality="Example",
                            preferred_foot="right",
                            current_ability=60,
                            organisation_id=club.id,
                        )
                    )
                db.add_all(players)
                fixture = MatchFixture(
                    organisation_id=home.id,
                    opponent_organisation_id=away.id,
                    opponent_name=away.name,
                    kickoff_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
                    league_id=1,
                    status="scheduled",
                )
                db.add(fixture)
                await db.commit()

                await simulate_fixture(db, fixture.id)
                await db.commit()
                score = (fixture.home_score, fixture.away_score)
                event_snapshot = fixture.events
                await simulate_fixture(db, fixture.id)
                await db.commit()

                stats = list(
                    (await db.execute(select(MatchPlayerStat))).scalars().all()
                )
                careers = list((await db.execute(select(PlayerCareer))).scalars().all())
                assert fixture.status == "completed"
                assert (fixture.home_score, fixture.away_score) == score
                assert fixture.events == event_snapshot
                assert len(stats) == 2
                assert len(careers) == 2
                assert all(career.appearances == 1 for career in careers)
                table = build_league_table([home, away], [fixture])
                assert sum(row["played"] for row in table) == 2
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_admin_seasons_exposes_fixture_clubs_and_summary():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        try:
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory() as db:
                home = Organisation(name="Home", city="Metro", country="Example")
                away = Organisation(name="Away", city="Metro", country="Example")
                db.add_all([home, away])
                await db.flush()
                league = League(
                    name="Metro League",
                    city="Metro",
                    country="Example",
                    season="Season 1",
                    status="active",
                    created_at=datetime.now(timezone.utc),
                    season_starts_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
                )
                db.add(league)
                await db.flush()
                fixture = MatchFixture(
                    organisation_id=home.id,
                    opponent_organisation_id=away.id,
                    opponent_name=away.name,
                    kickoff_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
                    home_score=1,
                    away_score=0,
                    league_id=league.id,
                    status="completed",
                )
                db.add_all([
                    fixture,
                    LeagueParticipant(league_id=league.id, organisation_id=home.id),
                    LeagueParticipant(league_id=league.id, organisation_id=away.id),
                ])
                await db.commit()
                response = await admin_seasons(db, {"subject": "admin"})
                item = next(row for row in response["fixtures"] if row["id"] == fixture.id)
                assert item["away_organisation_id"] == away.id
                assert item["home_name"] == "Home"
                assert item["away_name"] == "Away"
                assert item["match_summary"]["score"] == "1-0"
                assert response["leagues"][0]["organisation_ids"] == [home.id, away.id]
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_authorized_match_detail_exposes_readiness_prediction_and_match_report():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        try:
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory() as db:
                home = Organisation(name="Home", city="Metro", country="Example")
                away = Organisation(name="Away", city="Metro", country="Example")
                db.add_all([home, away])
                await db.flush()
                player = Player(
                    first_name="Ada",
                    last_name="Forward",
                    age=21,
                    nationality="Example",
                    preferred_foot="right",
                    current_ability=72,
                    organisation_id=home.id,
                )
                db.add(player)
                await db.flush()
                fixture = MatchFixture(
                    organisation_id=home.id,
                    opponent_organisation_id=away.id,
                    opponent_name=away.name,
                    kickoff_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
                    home_score=1,
                    away_score=0,
                    status="completed",
                    events=[{
                        "minute": 30,
                        "type": "goal",
                        "club_id": home.id,
                        "player_id": player.id,
                        "assist_player_id": None,
                    }],
                )
                db.add(fixture)
                await db.flush()
                db.add(MatchPlayerStat(
                    fixture_id=fixture.id,
                    player_id=player.id,
                    organisation_id=home.id,
                    minutes=90,
                    goals=1,
                    assists=0,
                    rating=8.1,
                ))
                await db.commit()

                report = await match_centre(
                    fixture.id, db, {"organisation_id": home.id}
                )
                assert report["status"] == "completed"
                assert report["home_club_name"] == "Home"
                assert report["away_club_name"] == "Away"
                assert report["pre_match_prediction"] is None
                assert report["readiness"]["ready"] is False
                event = report["match_report"]["events"][0]
                assert event["player_name"] == "Ada Forward"
                assert event["description"] == "Goal by Ada Forward"
                stat = report["match_report"]["player_stats"][0]
                assert stat["player_name"] == "Ada Forward"
                assert stat["team_name"] == "Home"
                assert stat["rating"] == 8.1
        finally:
            await engine.dispose()

    asyncio.run(exercise())
