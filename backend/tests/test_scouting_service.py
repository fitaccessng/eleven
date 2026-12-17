import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import Base, Player, ScoutingWatchlist
from app.schemas.scouting import ScoutingWindowCreate
from app.services.scouting_service import ScoutingPeriodClosedError, ScoutingService


def test_scouting_period_gates_discovery_but_not_saved_watchlist():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                now = datetime.now(timezone.utc)
                service = ScoutingService(db)
                player = Player(
                    first_name="Ari",
                    last_name="Silva",
                    age=24,
                    nationality="Brazil",
                    preferred_foot="Right",
                    current_ability=72,
                )
                db.add(player)
                await db.commit()
                await db.refresh(player)

                closed = await service.window_status(now)
                assert closed["is_open"] is False
                assert closed["next_window"] is None
                with pytest.raises(ScoutingPeriodClosedError):
                    await service.add_to_watchlist("user-1", player.id, now)

                opens_at = now + timedelta(hours=1)
                closes_at = now + timedelta(hours=2)
                await service.create_window(
                    ScoutingWindowCreate(starts_at=opens_at, ends_at=closes_at),
                    created_by="admin-1",
                )
                open_status = await service.window_status(opens_at + timedelta(minutes=5))
                assert open_status["is_open"] is True
                assert open_status["current_window"]["starts_at"] == opens_at.isoformat()

                listed_player = await service.add_to_watchlist(
                    "user-1", player.id, opens_at + timedelta(minutes=5)
                )
                assert listed_player.id == player.id
                await service.add_to_watchlist("user-1", player.id, opens_at + timedelta(minutes=6))
                assert len(await service.watchlist("user-1")) == 1
                assert len(await service.watchlist("user-2")) == 0

                closed_status = await service.window_status(closes_at + timedelta(minutes=1))
                assert closed_status["is_open"] is False
                assert await service.watchlist("user-1") == [listed_player]
                assert await service.remove_from_watchlist("user-1", player.id)
                assert await service.watchlist("user-1") == []
                saved_ids = (
                    await db.execute(select(ScoutingWatchlist.id))
                ).scalars().all()
                assert saved_ids == []
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_scouting_windows_reject_overlap_and_naive_datetimes():
    with pytest.raises(ValueError, match="timezone"):
        ScoutingWindowCreate(
            starts_at=datetime(2030, 1, 1),
            ends_at=datetime(2030, 1, 2),
        )

    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                service = ScoutingService(db)
                start = datetime.now(timezone.utc) + timedelta(days=1)
                end = start + timedelta(days=2)
                await service.create_window(
                    ScoutingWindowCreate(starts_at=start, ends_at=end),
                    created_by="admin-1",
                )
                with pytest.raises(ValueError, match="overlap"):
                    await service.create_window(
                        ScoutingWindowCreate(
                            starts_at=start + timedelta(hours=1),
                            ends_at=end + timedelta(hours=1),
                        ),
                        created_by="admin-1",
                    )
        finally:
            await engine.dispose()

    asyncio.run(exercise())
