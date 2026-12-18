import asyncio
import logging
import random
import threading
from pathlib import Path
from typing import cast

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.concurrency import run_in_threadpool

from app.db.session import SessionLocal
from app.engines.player_engine import generate_player
from app.models import Organisation, Player, PlayerAttribute, PlayerPotential, PlayerPosition, PlayerStyle
from app.engines.player_engine.player_images import (
    ensure_player_portrait,
    generate_player_portrait_image,
    pollinations_api_configured,
    player_portrait_url,
)
from app.core.config import settings


logger = logging.getLogger(__name__)
_portrait_status_lock = threading.Lock()
_portrait_status: dict[str, object] = {
    "running": False,
    "job_type": None,
    "total": 0,
    "generated": 0,
    "succeeded": 0,
    "pending": 0,
    "attempted": 0,
    "queued": 0,
    "failed": 0,
    "current_player_id": None,
    "errors": [],
}


def begin_portrait_generation(job_type: str) -> bool:
    with _portrait_status_lock:
        if _portrait_status["running"]:
            return False
        _portrait_status.update({
            "running": True,
            "job_type": job_type,
            "total": 0,
            "generated": 0,
            "succeeded": 0,
            "pending": 0,
            "attempted": 0,
            "queued": 0,
            "failed": 0,
            "current_player_id": None,
            "errors": [],
        })
        return True


def update_portrait_generation(**values: object) -> None:
    with _portrait_status_lock:
        _portrait_status.update(values)


def portrait_generation_snapshot() -> dict[str, object]:
    with _portrait_status_lock:
        return {
            **_portrait_status,
            "errors": list(cast(list[dict[str, object]], _portrait_status["errors"])),
        }


def finish_portrait_generation() -> None:
    update_portrait_generation(running=False, current_player_id=None)


class PlayerPopulationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _output_dir() -> Path:
        return Path(__file__).resolve().parents[3] / "static" / "players"

    async def ensure_population(self, count: int = 1000) -> int:
        output_dir = self._output_dir()

        existing = await self.db.scalar(select(Player.id).limit(1))
        if existing is not None:
            players = (await self.db.execute(select(Player).options(
                selectinload(Player.positions)
            ))).scalars().all()
            for player in players:
                if any(
                    (output_dir / f"{player.id}.{extension}").is_file()
                    for extension in ("png", "jpeg", "webp")
                ):
                    player.portrait_url = player_portrait_url(player.id)
                    continue
                primary = next((position.position for position in player.positions if position.is_primary), "CM")
                player.portrait_url = ensure_player_portrait(
                    output_dir, player.id, player.first_name, player.last_name,
                    player.nationality, primary,
                )
                player.portrait_url = player_portrait_url(player.id)
            await self.db.commit()
            return await self.db.scalar(select(func.count()).select_from(Player)) or 0

        created = 0
        used_names: set[tuple[str, str, str]] = set()
        for seed in range(count):
            data = generate_player(seed=seed)
            attempts = 0
            identity_key = (data["first_name"], data["last_name"], data["nationality"])
            while identity_key in used_names and attempts < 100:
                data = generate_player(seed=(seed * 7919 + attempts + 1))
                identity_key = (data["first_name"], data["last_name"], data["nationality"])
                attempts += 1
            used_names.add(identity_key)
            true_potential = data.pop("true_potential")
            positions = data.pop("position_records")
            styles = data.pop("style_records")
            attributes = data.pop("attribute_records")

            player = Player(**data)
            player.attributes = PlayerAttribute(**attributes)
            estimated = max(data["current_ability"], min(99, true_potential))
            player.potential = PlayerPotential(
                true_potential=true_potential,
                estimated_potential=estimated,
                development_curve=("Early" if seed % 3 == 0 else ("Late" if seed % 5 == 0 else "Standard")),
            )
            player.positions = [PlayerPosition(**record) for record in positions]
            player.styles = [PlayerStyle(**record) for record in styles]
            self.db.add(player)
            await self.db.flush()
            primary = positions[0]["position"]
            player.portrait_url = ensure_player_portrait(
                output_dir, player.id, player.first_name, player.last_name,
                player.nationality, primary,
            )
            created += 1
        await self.db.commit()
        return created

    async def add_players(self, count: int = 500) -> int:
        output_dir = self._output_dir()
        existing_count = await self.db.scalar(select(func.count()).select_from(Player)) or 0
        count = min(count, max(0, 1500 - existing_count))
        if count == 0:
            return 0

        for _ in range(count):
            data = generate_player()
            true_potential = data.pop("true_potential")
            positions = data.pop("position_records")
            styles = data.pop("style_records")
            attributes = data.pop("attribute_records")

            rng = random.Random()
            player = Player(**data)
            player.attributes = PlayerAttribute(**attributes)
            player.potential = PlayerPotential(
                true_potential=true_potential,
                estimated_potential=max(
                    data["current_ability"],
                    min(99, true_potential + rng.randint(-7, 7)),
                ),
                development_curve=rng.choice(["Early", "Standard", "Late"]),
            )
            player.positions = [PlayerPosition(**record) for record in positions]
            player.styles = [PlayerStyle(**record) for record in styles]
            self.db.add(player)
            await self.db.flush()

            primary = next(
                (record["position"] for record in positions if record["is_primary"]),
                "CM",
            )
            player.portrait_url = ensure_player_portrait(
                output_dir,
                player.id,
                player.first_name,
                player.last_name,
                player.nationality,
                primary,
            )
            player.portrait_url = player_portrait_url(player.id)

        await self.db.commit()
        return count

    async def generate_missing_portraits(self) -> int:
        return await self.generate_missing_portraits_limited(1000)

    async def generate_missing_portraits_limited(self, limit: int = 1000) -> int:
        if not pollinations_api_configured():
            raise RuntimeError("Configure POLLINATIONS_API_KEY before generating player portraits")

        output_dir = self._output_dir()
        players = (
            await self.db.execute(
                select(Player)
                .options(selectinload(Player.positions))
                .order_by(Player.id)
            )
        ).scalars().all()
        existing_images = [
            player for player in players
            if self._has_generated_portrait(output_dir, player.id)
        ]
        missing_players = [
            player for player in players
            if not self._has_generated_portrait(output_dir, player.id)
        ]
        queued_players = missing_players[:max(1, min(limit, 1000))]
        organisation_styles = dict(
            (await self.db.execute(select(Organisation.id, Organisation.crest_style))).all()
        )
        update_portrait_generation(
            total=len(players),
            generated=len(existing_images),
            succeeded=0,
            pending=len(missing_players),
            attempted=0,
            queued=len(queued_players),
            failed=0,
            current_player_id=None,
            errors=[],
        )

        generated = 0
        batch_size = max(1, min(settings.portrait_batch_size, 50))
        for batch_start in range(0, len(queued_players), batch_size):
            batch = queued_players[batch_start:batch_start + batch_size]
            for player in batch:
                update_portrait_generation(
                    current_player_id=player.id,
                    attempted=int(portrait_generation_snapshot()["attempted"]) + 1,
                )
                primary = next(
                    (position.position for position in player.positions if position.is_primary),
                    "CM",
                )
                try:
                    portrait_url = await run_in_threadpool(
                        generate_player_portrait_image,
                        output_dir,
                        player.id,
                        player.first_name,
                        player.last_name,
                        player.age,
                        player.nationality,
                        primary,
                        player.organisation_id,
                        organisation_styles.get(player.organisation_id),
                    )
                except Exception as exc:
                    message = str(exc)[:240]
                    logger.warning("Portrait generation failed for player %s: %s", player.id, message)
                    errors = portrait_generation_snapshot()["errors"]
                    update_portrait_generation(
                        failed=int(portrait_generation_snapshot()["failed"]) + 1,
                        pending=max(0, len(missing_players) - generated - int(portrait_generation_snapshot()["failed"]) - 1),
                        errors=[*errors, {"player_id": player.id, "message": message}],
                    )
                else:
                    player.portrait_url = portrait_url
                    await self.db.commit()
                    generated += 1
                    update_portrait_generation(
                        generated=len(existing_images) + generated,
                        succeeded=int(portrait_generation_snapshot()["succeeded"]) + 1,
                        pending=max(0, len(missing_players) - generated - int(portrait_generation_snapshot()["failed"])),
                    )

                if settings.portrait_request_interval_seconds > 0:
                    await asyncio.sleep(settings.portrait_request_interval_seconds)

            if batch_start + batch_size < len(queued_players) and settings.portrait_batch_pause_seconds > 0:
                await asyncio.sleep(settings.portrait_batch_pause_seconds)

        return generated

    async def regenerate_portrait(self, player_id: int) -> str:
        if not pollinations_api_configured():
            raise RuntimeError("Configure POLLINATIONS_API_KEY before generating player portraits")
        player = await self.get_player_with_positions(player_id)
        if player is None:
            raise ValueError(f"Player {player_id} was not found")
        primary = next(
            (position.position for position in player.positions if position.is_primary),
            "CM",
        )
        organisation_style = None
        if player.organisation_id is not None:
            organisation_style = await self.db.scalar(
                select(Organisation.crest_style).where(
                    Organisation.id == player.organisation_id
                )
            )
        portrait_url = await run_in_threadpool(
            generate_player_portrait_image,
            self._output_dir(),
            player.id,
            player.first_name,
            player.last_name,
            player.age,
            player.nationality,
            primary,
            player.organisation_id,
            organisation_style,
            True,
        )
        player.portrait_url = portrait_url
        await self.db.commit()
        return portrait_url

    async def get_player_with_positions(self, player_id: int) -> Player | None:
        result = await self.db.execute(
            select(Player)
            .options(selectinload(Player.positions))
            .where(Player.id == player_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    def _has_generated_portrait(output_dir: Path, player_id: int) -> bool:
        return any(
            (output_dir / f"{player_id}.{extension}").is_file()
            for extension in ("png", "jpeg", "webp")
        )

    async def portrait_generation_status(self) -> dict[str, object]:
        player_ids = (await self.db.execute(select(Player.id))).scalars().all()
        output_dir = self._output_dir()
        generated = sum(
            1
            for player_id in player_ids
            if self._has_generated_portrait(output_dir, player_id)
        )
        total = len(player_ids)
        snapshot = portrait_generation_snapshot()
        pending = (
            int(snapshot["pending"])
            if snapshot["job_type"] == "batch"
            else max(0, total - generated)
        )
        return {
            **snapshot,
            "total": total,
            "generated": generated,
            "pending": pending,
        }


async def generate_missing_player_portraits(limit: int = 1000) -> int:
    try:
        async with SessionLocal() as db:
            return await PlayerPopulationService(db).generate_missing_portraits_limited(limit)
    finally:
        finish_portrait_generation()


async def regenerate_player_portrait(player_id: int) -> None:
    try:
        async with SessionLocal() as db:
            await PlayerPopulationService(db).regenerate_portrait(player_id)
        update_portrait_generation(
            succeeded=int(portrait_generation_snapshot()["succeeded"]) + 1,
        )
    except (RuntimeError, OSError, ValueError) as exc:
        message = str(exc)[:240]
        logger.warning("Portrait regeneration failed for player %s: %s", player_id, message)
        errors = portrait_generation_snapshot()["errors"]
        update_portrait_generation(
            failed=int(portrait_generation_snapshot()["failed"]) + 1,
            errors=[*errors, {"player_id": player_id, "message": message}],
        )
    finally:
        finish_portrait_generation()
