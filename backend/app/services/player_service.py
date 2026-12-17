import random
from pathlib import Path

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.concurrency import run_in_threadpool

from app.engines.player_engine import generate_player
from app.models import Player, PlayerAttribute, PlayerPotential, PlayerPosition, PlayerStyle, PlayerValuation
from app.services.organisation_service import OrganisationService
from app.engines.player_engine.player_images import (
    ensure_player_portrait,
    generate_player_portrait_image,
    pollinations_api_configured,
)


class PlayerService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _players_query(self):
        return select(Player).options(
            selectinload(Player.attributes),
            selectinload(Player.potential),
            selectinload(Player.positions),
            selectinload(Player.styles),
        )

    async def list_players(self) -> list[Player]:
        result = await self.db.execute(self._players_query().order_by(Player.id))
        return list(result.scalars().unique().all())

    async def list_players_for_organisation(self, organisation_id: int | None) -> list[Player]:
        if organisation_id is None:
            return []
        await OrganisationService(self.db).release_expired_loans(organisation_id)
        result = await self.db.execute(
            self._players_query()
            .where(
                or_(
                    Player.organisation_id == organisation_id,
                    Player.loaned_to_organisation_id == organisation_id,
                )
            )
            .order_by(Player.id)
        )
        return list(result.scalars().unique().all())

    async def get_player(self, player_id: int) -> Player | None:
        result = await self.db.execute(self._players_query().where(Player.id == player_id))
        return result.scalar_one_or_none()

    async def generate(self, seed: int | None = None) -> Player:
        if not pollinations_api_configured():
            raise RuntimeError("Configure POLLINATIONS_API_KEY before generating player portraits")

        data = generate_player(seed=seed)
        true_potential = data.pop("true_potential")
        position_records = data.pop("position_records")
        style_records = data.pop("style_records")
        attribute_records = data.pop("attribute_records")

        rng = random.Random(seed)
        estimated_potential = max(
            data["current_ability"],
            min(99, true_potential + rng.randint(-7, 7)),
        )

        player = Player(**data)
        player.attributes = PlayerAttribute(**attribute_records)
        player.potential = PlayerPotential(
            true_potential=true_potential,
            estimated_potential=estimated_potential,
            development_curve=rng.choice(["Early", "Standard", "Late"]),
        )
        player.positions = [PlayerPosition(**record) for record in position_records]
        player.styles = [PlayerStyle(**record) for record in style_records]

        self.db.add(player)
        await self.db.commit()
        await self.db.refresh(player)
        primary = next((position.position for position in player.positions if position.is_primary), "CM")
        output_dir = Path(__file__).resolve().parents[3] / "static" / "players"
        player.portrait_url = ensure_player_portrait(
            output_dir, player.id, player.first_name, player.last_name,
            player.nationality, primary,
        )
        await self.db.commit()
        player.portrait_url = await run_in_threadpool(
            generate_player_portrait_image,
            output_dir,
            player.id,
            player.first_name,
            player.last_name,
            player.age,
            player.nationality,
            primary,
            player.organisation_id,
        )
        await self.db.commit()
        await self.db.refresh(player)
        return await self.get_player(player.id)  # type: ignore[return-value]
