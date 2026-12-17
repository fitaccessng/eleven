import asyncio
import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.engines.player_engine import generate_player
from app.api.routes.system import run_admin_player_engine
from app.api.routes.players import get_player
from app.models import (
    Base,
    Player,
    PlayerAttribute,
    PlayerHistory,
    PlayerPotential,
    PlayerPosition,
    PlayerStyle,
)
from app.engines.player_engine.player_images import player_portrait_url
from app.services.player_engine_service import PlayerEngineService
from app.services.player_service import PlayerService


EXPECTED_ENGINES = {
    "ability", "attributes", "career", "development", "fatigue", "fitness", "form",
    "injuries", "match_engine_integration", "match_rating", "morale", "performance",
    "performance_calculator", "personality_effects", "player_lifecycle",
    "player_validation", "potential", "positions", "progression", "recovery",
    "retirement", "training", "valuation",
}


def test_player_engine_report_is_saved_once_without_applying_projections():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                data = generate_player(seed=26)
                true_potential = data.pop("true_potential")
                positions = data.pop("position_records")
                styles = data.pop("style_records")
                attributes = data.pop("attribute_records")
                data["portrait_url"] = "/images/players/test.svg"
                player = Player(**data)
                player.attributes = PlayerAttribute(**attributes)
                player.potential = PlayerPotential(
                    true_potential=true_potential,
                    estimated_potential=true_potential,
                    development_curve="Standard",
                )
                player.positions = [PlayerPosition(**position) for position in positions]
                player.styles = [PlayerStyle(**style) for style in styles]
                db.add(player)
                await db.commit()

                original_ability = player.current_ability
                original_attributes = dict(attributes)
                service = PlayerEngineService(db)
                report = await service.engine_report(player.id)
                repeated_report = await service.engine_report(player.id)
                refreshed_report = await service.engine_report(player.id, refresh=True)

                saved_reports = (
                    await db.execute(
                        select(PlayerHistory).where(
                            PlayerHistory.player_id == player.id,
                            PlayerHistory.category == "engine_report",
                        )
                    )
                ).scalars().all()
                saved_player = await service._player(player.id)

                assert report is not None
                assert set(report["engines"]) == EXPECTED_ENGINES
                assert report["engines"]["player_validation"] == {"valid": True}
                assert report["engines"]["performance"]["match_rating"] == (
                    report["engines"]["performance_calculator"]["match_rating"]
                )
                assert report == repeated_report
                assert refreshed_report == report
                assert len(saved_reports) == 1
                assert json.loads(saved_reports[0].payload) == report
                assert saved_player is not None
                assert saved_player.current_ability == original_ability
                assert {
                    name: getattr(saved_player.attributes, name)
                    for name in attributes
                } == original_attributes
                assert report["assumptions"]["match_minutes"] == 90
                assert "do not update player state" in report["assumptions"]["note"]
                for engine_name in sorted(EXPECTED_ENGINES):
                    engine_run = await run_admin_player_engine(
                        player.id,
                        engine_name,
                        {},
                        db,
                        {"subject": "admin-1"},
                    )
                    assert engine_run["saved"] is True
                    assert engine_run["output"] == report["engines"][engine_name]

                saved_player = await service._player(player.id)
                assert saved_player is not None
                assert {
                    name: getattr(saved_player.attributes, name)
                    for name in attributes
                } == original_attributes
                saved_runs = (
                    await db.execute(
                        select(PlayerHistory).where(
                            PlayerHistory.player_id == player.id,
                            PlayerHistory.category == "engine_run",
                        )
                    )
                ).scalars().all()
                assert len(saved_runs) == len(EXPECTED_ENGINES)
                assert {json.loads(run.payload)["engine"] for run in saved_runs} == EXPECTED_ENGINES
                public_engine_runs = await service.saved_engine_runs(player.id)
                assert {run["engine"] for run in public_engine_runs} == EXPECTED_ENGINES
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_engine_reports_are_distinct_for_all_1000_seeded_players():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                for seed in range(1000):
                    data = generate_player(seed=seed)
                    true_potential = data.pop("true_potential")
                    positions = data.pop("position_records")
                    styles = data.pop("style_records")
                    attributes = data.pop("attribute_records")
                    data["portrait_url"] = player_portrait_url(seed + 1)

                    player = Player(**data)
                    player.attributes = PlayerAttribute(**attributes)
                    player.potential = PlayerPotential(
                        true_potential=true_potential,
                        estimated_potential=true_potential,
                        development_curve="Standard",
                    )
                    player.positions = [PlayerPosition(**position) for position in positions]
                    player.styles = [PlayerStyle(**style) for style in styles]
                    db.add(player)
                    if seed % 100 == 99:
                        await db.flush()
                await db.commit()

                player_ids = (await db.execute(select(Player.id).order_by(Player.id))).scalars().all()
                service = PlayerEngineService(db)
                ratings = set()
                for player_id in player_ids:
                    report = await service.engine_report(player_id)
                    assert report is not None
                    assert set(report["engines"]) == EXPECTED_ENGINES
                    ratings.add(report["engines"]["performance"]["match_rating"])

                saved_report_count = await db.scalar(
                    select(PlayerHistory.id).where(
                        PlayerHistory.category == "engine_report"
                    ).order_by(PlayerHistory.id.desc()).limit(1)
                )
                assert len(player_ids) == 1000
                assert len(ratings) > 20
                assert saved_report_count == 1000
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_player_detail_remains_available_when_engine_data_is_incomplete():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                data = generate_player(seed=26)
                for key in ("true_potential", "position_records", "style_records", "attribute_records"):
                    data.pop(key)
                player = Player(**data)
                db.add(player)
                await db.commit()

                profile = await get_player(
                    player.id,
                    PlayerService(db),
                    PlayerEngineService(db),
                    {"subject": "test-user", "role": "admin", "organisation_id": None},
                )

                assert profile["id"] == player.id
                assert profile["engine_report"] is None
                assert profile["market_value_eur"] >= 0
        finally:
            await engine.dispose()

    asyncio.run(exercise())
