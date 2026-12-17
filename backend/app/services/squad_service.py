from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Organisation, Player, SquadPlan
from app.schemas.squad import SquadPlanUpdate
from app.services.organisation_service import OrganisationService


class SquadService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_squad(self, organisation_id: int | None) -> dict:
        organisation = await self._organisation(organisation_id)
        await OrganisationService(self.db).release_expired_loans(organisation.id)
        players = await self._players(organisation.id)
        plan = await self.db.scalar(
            select(SquadPlan).where(SquadPlan.organisation_id == organisation.id)
        )
        return {
            "organisation": {
                "id": organisation.id,
                "name": organisation.name,
                "crest_style": organisation.crest_style,
                "cash_balance_usd": organisation.cash_balance_usd,
            },
            "players": players,
            "plan": self._plan_data(plan),
        }

    async def save_plan(
        self,
        organisation_id: int | None,
        request: SquadPlanUpdate,
    ) -> dict:
        organisation = await self._organisation(organisation_id)
        roster_ids = {
            player_id
            for player_id in (
                await self.db.scalars(
                    select(Player.id).where(
                        or_(
                            Player.organisation_id == organisation.id,
                            Player.loaned_to_organisation_id == organisation.id,
                        )
                    )
                )
            ).all()
        }
        selected_ids = set(request.starting_player_ids + request.substitute_player_ids)
        if not selected_ids <= roster_ids:
            raise ValueError("Lineup players must belong to your organisation")

        plan = await self.db.scalar(
            select(SquadPlan).where(SquadPlan.organisation_id == organisation.id)
        )
        if plan is None:
            plan = SquadPlan(
                organisation_id=organisation.id,
                formation=request.formation,
                tactic=request.tactic,
                starting_player_ids=request.starting_player_ids,
                substitute_player_ids=request.substitute_player_ids,
                updated_at=datetime.now(timezone.utc),
            )
            self.db.add(plan)
        else:
            plan.formation = request.formation
            plan.tactic = request.tactic
            plan.starting_player_ids = request.starting_player_ids
            plan.substitute_player_ids = request.substitute_player_ids
            plan.updated_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(plan)
        return self._plan_data(plan)

    async def _organisation(self, organisation_id: int | None) -> Organisation:
        if organisation_id is None:
            raise PermissionError("A club is required to manage a squad")
        organisation = await self.db.get(Organisation, organisation_id)
        if organisation is None:
            raise LookupError("Club not found")
        return organisation

    async def _players(self, organisation_id: int) -> list[Player]:
        result = await self.db.execute(
            select(Player)
            .options(
                selectinload(Player.attributes),
                selectinload(Player.potential),
                selectinload(Player.positions),
                selectinload(Player.styles),
            )
            .where(
                or_(
                    Player.organisation_id == organisation_id,
                    Player.loaned_to_organisation_id == organisation_id,
                )
            )
            .order_by(Player.current_ability.desc(), Player.id)
        )
        return list(result.scalars().unique().all())

    @staticmethod
    def _plan_data(plan: SquadPlan | None) -> dict:
        if plan is None:
            return {
                "formation": "4-3-3",
                "tactic": "balanced",
                "starting_player_ids": [],
                "substitute_player_ids": [],
                "updated_at": None,
            }
        return {
            "formation": plan.formation,
            "tactic": plan.tactic,
            "starting_player_ids": plan.starting_player_ids,
            "substitute_player_ids": plan.substitute_player_ids,
            "updated_at": plan.updated_at,
        }
