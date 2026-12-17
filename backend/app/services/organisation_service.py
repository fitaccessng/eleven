from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Organisation,
    OrganisationTransaction,
    Player,
    PlayerDeal,
    PlayerValuation,
    TransferWindow,
)
from app.schemas.organisation import PlayerDealCreate
from app.services.currency_service import currency_service


class OrganisationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def overview(self, organisation_id: int | None) -> dict:
        organisation = await self._organisation(organisation_id)
        now = datetime.now(timezone.utc)
        await self.release_expired_loans(organisation.id, now)
        roster_count = await self.db.scalar(
            select(func.count(Player.id)).where(
                or_(
                    Player.organisation_id == organisation.id,
                    Player.loaned_to_organisation_id == organisation.id,
                )
            )
        )
        latest_market_value = (
            select(PlayerValuation.market_value)
            .where(PlayerValuation.player_id == Player.id)
            .order_by(PlayerValuation.id.desc())
            .limit(1)
            .scalar_subquery()
        )
        outgoing = await self.db.execute(
            select(Player, latest_market_value.label("market_value_usd"))
            .where(
                or_(
                    Player.organisation_id == organisation.id,
                    Player.loaned_to_organisation_id == organisation.id,
                )
            )
            .order_by(Player.current_ability.desc(), Player.id)
        )
        roster = list(outgoing.all())
        transaction_result = await self.db.execute(
            select(OrganisationTransaction)
            .where(OrganisationTransaction.organisation_id == organisation.id)
            .order_by(OrganisationTransaction.created_at.desc(), OrganisationTransaction.id.desc())
            .limit(10)
        )
        return {
            "organisation": {
                "id": organisation.id,
                "name": organisation.name,
                "city": organisation.city,
                "country": organisation.country,
                "level": organisation.level,
                "reputation": organisation.reputation,
                "scout_credits": organisation.scout_credits,
                "cash_balance_usd": organisation.cash_balance_usd,
                "crest_style": organisation.crest_style,
                "crest_data": organisation.crest_data,
            },
            "roster_count": roster_count or 0,
            "owned_roster_count": sum(player.organisation_id == organisation.id for player, _ in roster),
            "players": [
                {
                    "id": player.id,
                    "first_name": player.first_name,
                    "last_name": player.last_name,
                    "age": player.age,
                    "nationality": player.nationality,
                    "current_ability": player.current_ability,
                    "contract_years": player.contract_years,
                    "market_value_usd": market_value or 0,
                    "loaned_to_organisation_id": player.loaned_to_organisation_id,
                    "loan_ends_at": player.loan_ends_at,
                    "is_owned": player.organisation_id == organisation.id,
                }
                for player, market_value in roster
            ],
            "recent_transactions": [
                self._transaction_data(transaction)
                for transaction in transaction_result.scalars().all()
            ],
        }

    async def create_deal(
        self,
        buyer_organisation_id: int | None,
        request: PlayerDealCreate,
    ) -> dict:
        buyer = await self._organisation(buyer_organisation_id)
        now = datetime.now(timezone.utc)
        transfer_window = await self.db.scalar(select(TransferWindow).order_by(TransferWindow.created_at.desc()).limit(1))
        if transfer_window is not None:
            opens = transfer_window.opens_at if transfer_window.opens_at.tzinfo else transfer_window.opens_at.replace(tzinfo=timezone.utc)
            closes = transfer_window.closes_at if transfer_window.closes_at.tzinfo else transfer_window.closes_at.replace(tzinfo=timezone.utc)
            if transfer_window.status != 'open' or not (opens <= now < closes):
                raise ValueError('The transfer window is closed')
        else:
            raise ValueError('The transfer window is closed')
        player = await self.db.get(Player, request.player_id)
        if player is None:
            raise LookupError("Player not found")
        seller_id = player.organisation_id
        if seller_id is None:
            raise ValueError("This player is not currently contracted to a club")
        if seller_id == buyer.id:
            raise ValueError("You cannot make an offer for your own player")
        if player.loaned_to_organisation_id is not None:
            raise ValueError("This player is already on loan")
        seller = await self._organisation(seller_id)
        pending = await self.db.scalar(
            select(PlayerDeal.id).where(
                PlayerDeal.player_id == player.id,
                PlayerDeal.status == "pending",
            )
        )
        if pending is not None:
            raise ValueError("A pending offer already exists for this player")

        currency_service.get_rates()
        preferred_currency = getattr(buyer, "preferred_currency", "USD")
        conversion = currency_service.convert_usd(request.amount_usd, preferred_currency)
        deal = PlayerDeal(
            player_id=player.id,
            buyer_organisation_id=buyer.id,
            seller_organisation_id=seller.id,
            deal_type=request.deal_type,
            amount_usd=request.amount_usd,
            currency_used=conversion["currency"],
            exchange_rate=conversion["exchange_rate"],
            converted_amount=float(conversion["converted_amount"]),
            loan_months=request.loan_months,
            status="pending",
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(deal)
        await self.db.commit()
        await self.db.refresh(deal)
        return self._deal_data(deal, player)

    async def decide_deal(
        self,
        seller_organisation_id: int | None,
        deal_id: int,
        accepted: bool,
    ) -> dict:
        seller = await self._organisation(seller_organisation_id)
        deal = await self.db.get(PlayerDeal, deal_id)
        if deal is None:
            raise LookupError("Player offer not found")
        if deal.seller_organisation_id != seller.id:
            raise PermissionError("Only the player's owning club can respond to this offer")
        if deal.status != "pending":
            raise ValueError("This offer has already been resolved")
        claimed = await self.db.execute(
            update(PlayerDeal)
            .where(PlayerDeal.id == deal.id, PlayerDeal.status == "pending")
            .values(status="processing")
        )
        if claimed.rowcount != 1:
            await self.db.rollback()
            raise ValueError("This offer has already been resolved")
        deal.status = "processing"
        player = await self.db.get(Player, deal.player_id)
        if player is None or player.organisation_id != seller.id:
            deal.status = "rejected"
            deal.responded_at = datetime.now(timezone.utc)
            await self.db.commit()
            raise ValueError("The player is no longer available from this club")

        buyer = await self._organisation(deal.buyer_organisation_id)

        now = datetime.now(timezone.utc)
        if accepted:
            debited = await self.db.execute(
                update(Organisation)
                .where(
                    Organisation.id == buyer.id,
                    Organisation.cash_balance_usd >= deal.amount_usd,
                )
                .values(
                    cash_balance_usd=Organisation.cash_balance_usd - deal.amount_usd
                )
            )
            if debited.rowcount != 1:
                await self.db.rollback()
                raise ValueError("The buyer no longer has enough USD to complete this deal")
            await self.db.execute(
                update(Organisation)
                .where(Organisation.id == seller.id)
                .values(
                    cash_balance_usd=Organisation.cash_balance_usd + deal.amount_usd
                )
            )
            buyer_currency = getattr(buyer, "preferred_currency", "USD")
            seller_currency = getattr(seller, "preferred_currency", "USD")
            buyer_conversion = currency_service.convert_usd(deal.amount_usd, buyer_currency)
            seller_conversion = currency_service.convert_usd(deal.amount_usd, seller_currency)
            buyer_description = f"{deal.deal_type.title()} fee: {player.first_name} {player.last_name}"
            seller_description = f"{deal.deal_type.title()} income: {player.first_name} {player.last_name}"
            self.db.add_all([
                OrganisationTransaction(
                    organisation_id=buyer.id,
                    player_id=player.id,
                    deal_id=deal.id,
                    amount_usd=-deal.amount_usd,
                    currency_used=buyer_conversion["currency"],
                    exchange_rate=buyer_conversion["exchange_rate"],
                    converted_amount=-float(buyer_conversion["converted_amount"]),
                    category=f"{deal.deal_type}_fee",
                    description=buyer_description,
                    created_at=now,
                ),
                OrganisationTransaction(
                    organisation_id=seller.id,
                    player_id=player.id,
                    deal_id=deal.id,
                    amount_usd=deal.amount_usd,
                    currency_used=seller_conversion["currency"],
                    exchange_rate=seller_conversion["exchange_rate"],
                    converted_amount=float(seller_conversion["converted_amount"]),
                    category=f"{deal.deal_type}_income",
                    description=seller_description,
                    created_at=now,
                ),
            ])
            if deal.deal_type == "transfer":
                player.organisation_id = buyer.id
                player.loaned_to_organisation_id = None
                player.loan_ends_at = None
            else:
                loan_ends_at = now + timedelta(days=(deal.loan_months or 1) * 30)
                player.loaned_to_organisation_id = buyer.id
                player.loan_ends_at = loan_ends_at
                deal.loan_ends_at = loan_ends_at
        deal.status = "accepted" if accepted else "rejected"
        deal.responded_at = now
        await self.db.commit()
        return self._deal_data(deal, player)

    async def release_expired_loans(
        self,
        organisation_id: int,
        now: datetime | None = None,
    ) -> None:
        current_time = now or datetime.now(timezone.utc)
        result = await self.db.execute(
            select(Player).where(
                Player.loaned_to_organisation_id == organisation_id,
                Player.loan_ends_at <= current_time,
            )
        )
        players = list(result.scalars().all())
        for player in players:
            player.loaned_to_organisation_id = None
            player.loan_ends_at = None
        if players:
            await self.db.commit()

    async def _organisation(self, organisation_id: int | None) -> Organisation:
        if organisation_id is None:
            raise PermissionError("A club is required to manage organisation data")
        organisation = await self.db.get(Organisation, organisation_id)
        if organisation is None:
            raise LookupError("Club not found")
        return organisation

    @staticmethod
    def _transaction_data(transaction: OrganisationTransaction) -> dict:
        return {
            "id": transaction.id,
            "player_id": transaction.player_id,
            "deal_id": transaction.deal_id,
            "amount_usd": transaction.amount_usd,
            "currency_used": transaction.currency_used,
            "exchange_rate": transaction.exchange_rate,
            "converted_amount": transaction.converted_amount,
            "category": transaction.category,
            "description": transaction.description,
            "created_at": transaction.created_at,
        }

    @staticmethod
    def _deal_data(deal: PlayerDeal, player: Player) -> dict:
        return {
            "id": deal.id,
            "player_id": deal.player_id,
            "player_name": f"{player.first_name} {player.last_name}",
            "deal_type": deal.deal_type,
            "amount_usd": deal.amount_usd,
            "currency_used": deal.currency_used,
            "exchange_rate": deal.exchange_rate,
            "converted_amount": deal.converted_amount,
            "loan_months": deal.loan_months,
            "buyer_organisation_id": deal.buyer_organisation_id,
            "seller_organisation_id": deal.seller_organisation_id,
            "status": deal.status,
            "created_at": deal.created_at,
            "responded_at": deal.responded_at,
            "loan_ends_at": deal.loan_ends_at,
        }
