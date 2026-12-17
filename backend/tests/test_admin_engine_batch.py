import asyncio

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes import system
from app.engines.player_engine import generate_player
from app.models import (
    Base,
    EngineBatchJob,
    Player,
    PlayerAttribute,
    PlayerHistory,
    PlayerPotential,
    PlayerPosition,
    PlayerStyle,
)


def _make_player(seed: int, *, include_engine_data: bool) -> Player:
    data = generate_player(seed=seed)
    if include_engine_data:
        true_potential = data.pop('true_potential')
        positions = data.pop('position_records')
        styles = data.pop('style_records')
        attributes = data.pop('attribute_records')
    else:
        data.pop('true_potential')
        data.pop('position_records')
        data.pop('style_records')
        data.pop('attribute_records')
        return Player(**data)

    player = Player(**data)
    player.attributes = PlayerAttribute(**attributes)
    player.potential = PlayerPotential(
        true_potential=true_potential,
        estimated_potential=true_potential,
        development_curve='Standard',
    )
    player.positions = [PlayerPosition(**position) for position in positions]
    player.styles = [PlayerStyle(**style) for style in styles]
    return player


def test_admin_engine_batch_persists_progress_and_skips_incomplete_players(monkeypatch):
    async def exercise():
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            monkeypatch.setattr(system, 'SessionLocal', session_factory)
            async with session_factory() as db:
                complete_player = _make_player(24, include_engine_data=True)
                incomplete_player = _make_player(25, include_engine_data=False)
                db.add_all([complete_player, incomplete_player])
                await db.commit()

                background_tasks = BackgroundTasks()
                started = await system.run_admin_engines_for_all_players(
                    background_tasks,
                    db,
                    {'subject': 'admin-1'},
                )
                assert started['status'] == 'queued'
                assert started['total_players'] == 2
                assert len(background_tasks.tasks) == 1

                await system.process_admin_engine_batch(started['job_id'])
                status = await system.get_admin_engine_batch(
                    started['job_id'],
                    db,
                    {'subject': 'admin-1'},
                )
                job = await db.get(EngineBatchJob, started['job_id'])
                saved_runs = (
                    await db.execute(
                        select(PlayerHistory).where(
                            PlayerHistory.player_id == complete_player.id,
                            PlayerHistory.category == 'engine_run',
                        )
                    )
                ).scalars().all()

                assert job is not None
                assert status['status'] == 'completed'
                assert status['processed_players'] == 2
                assert status['succeeded_players'] == 1
                assert status['skipped_players'] == 1
                assert status['skipped_details'][0]['player_id'] == incomplete_player.id
                assert len(saved_runs) == 1
                assert await db.scalar(
                    select(PlayerHistory.id).where(
                        PlayerHistory.player_id == incomplete_player.id,
                        PlayerHistory.category == 'engine_run',
                    )
                ) is None
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_admin_batch_and_transfer_routes_are_registered():
    from app.main import app

    paths = {(route.path, method) for route in app.routes for method in getattr(route, 'methods', set())}
    assert ('/api/admin/engine/run-all', 'POST') in paths
    assert ('/api/admin/engine/run-all/{job_id}', 'GET') in paths
    assert ('/api/admin/transfers/window', 'GET') in paths
