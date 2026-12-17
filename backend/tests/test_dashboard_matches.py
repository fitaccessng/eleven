import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes.dashboard import dashboard_summary
from app.api.routes.matches import list_matches, match_session, schedule_match
from app.models import Base, MatchFixture, Organisation
from app.schemas.match_fixture import MatchFixtureCreate


def test_dashboard_returns_club_balance_and_next_scheduled_match():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                club = Organisation(name="Test Club", scout_credits=275)
                other_club = Organisation(name="Other Club", scout_credits=10)
                db.add_all([club, other_club])
                await db.flush()
                identity = {"organisation_id": club.id}
                other_identity = {"organisation_id": other_club.id}

                before_schedule = await dashboard_summary(db, identity)
                assert before_schedule["club"]["scout_credits"] == 275
                assert before_schedule["next_match"] is None

                kickoff = datetime.now(timezone.utc) + timedelta(days=2)
                fixture = await schedule_match(
                    MatchFixtureCreate(opponent_name="Riverside FC", kickoff_at=kickoff),
                    db,
                    identity,
                )
                assert fixture.opponent_name == "Riverside FC"
                assert await list_matches(db, other_identity) == []
                with pytest.raises(HTTPException) as error:
                    await schedule_match(
                        MatchFixtureCreate(opponent_name="Blocked FC", kickoff_at=kickoff),
                        db,
                        {"organisation_id": None},
                    )
                assert error.value.status_code == 403

                after_schedule = await dashboard_summary(db, identity)
                assert after_schedule["next_match"]["id"] == fixture.id
                assert after_schedule["next_match"]["kickoff_at"] == kickoff
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_match_session_preserves_keys_and_adds_upcoming_and_recent_results():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        try:
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory() as db:
                home = Organisation(name="Home Club")
                away = Organisation(name="Away Club")
                db.add_all([home, away])
                await db.flush()
                now = datetime.now(timezone.utc)
                upcoming = MatchFixture(
                    organisation_id=home.id,
                    opponent_organisation_id=away.id,
                    opponent_name=away.name,
                    kickoff_at=now + timedelta(days=1),
                    status="scheduled",
                )
                recent = MatchFixture(
                    organisation_id=home.id,
                    opponent_organisation_id=away.id,
                    opponent_name=away.name,
                    kickoff_at=now - timedelta(days=1),
                    home_score=2,
                    away_score=1,
                    status="completed",
                    events=[{"type": "goal", "minute": 30}],
                )
                db.add_all([upcoming, recent])
                await db.commit()
                response = await match_session(db, {"organisation_id": home.id})
                assert response["organisation_name"] == "Home Club"
                assert "live_match" in response
                assert "scheduling_allowed" in response
                assert "session_ends_at" in response
                assert response["upcoming_matches"][0]["away_name"] == "Away Club"
                assert response["recent_results"][0]["match_summary"]["score"] == "2-1"
                assert response["recent_results"][0]["events"] == [
                    {"type": "goal", "minute": 30}
                ]
        finally:
            await engine.dispose()

    asyncio.run(exercise())
