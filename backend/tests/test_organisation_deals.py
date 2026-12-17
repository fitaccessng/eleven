import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import (
    Base,
    Organisation,
    OrganisationTransaction,
    Player,
    PlayerDeal,
    TransferWindow,
)
from app.schemas.organisation import PlayerDealCreate
from app.services.organisation_service import OrganisationService


async def open_transfer_window(db):
    now = datetime.now(timezone.utc)
    db.add(
        TransferWindow(
            opens_at=now - timedelta(days=1),
            closes_at=now + timedelta(days=1),
            status="open",
            created_by="admin-1",
            created_at=now,
        )
    )
    await db.flush()


def test_transfer_offer_moves_player_and_records_both_cash_entries():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                seller = Organisation(name="Seller FC", cash_balance_usd=50_000)
                buyer = Organisation(name="Buyer FC", cash_balance_usd=100_000)
                player = Player(
                    first_name="Ari",
                    last_name="Silva",
                    age=24,
                    nationality="Brazil",
                    preferred_foot="Right",
                    current_ability=72,
                )
                db.add_all([seller, buyer, player])
                await db.flush()
                player.organisation_id = seller.id
                await open_transfer_window(db)
                service = OrganisationService(db)
                deal = await service.create_deal(
                    buyer.id,
                    PlayerDealCreate(player_id=player.id, deal_type="transfer", amount_usd=40_000),
                )
                assert deal["status"] == "pending"
                assert player.organisation_id == seller.id

                await service.decide_deal(seller.id, deal["id"], accepted=True)
                assert player.organisation_id == buyer.id
                assert seller.cash_balance_usd == 90_000
                assert buyer.cash_balance_usd == 60_000
                transactions = (
                    await db.scalars(select(OrganisationTransaction).order_by(OrganisationTransaction.id))
                ).all()
                assert [entry.amount_usd for entry in transactions] == [-40_000, 40_000]
                saved_deal = await db.get(PlayerDeal, deal["id"])
                assert saved_deal is not None
                assert saved_deal.status == "accepted"
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_loan_offer_tracks_borrowing_club_and_expires_on_club_read():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                owner = Organisation(name="Owner FC", cash_balance_usd=0)
                borrower = Organisation(name="Borrower FC", cash_balance_usd=100_000)
                player = Player(
                    first_name="Mina",
                    last_name="Costa",
                    age=20,
                    nationality="Portugal",
                    preferred_foot="Left",
                    current_ability=64,
                )
                db.add_all([owner, borrower, player])
                await db.flush()
                player.organisation_id = owner.id
                await open_transfer_window(db)
                service = OrganisationService(db)
                deal = await service.create_deal(
                    borrower.id,
                    PlayerDealCreate(
                        player_id=player.id,
                        deal_type="loan",
                        amount_usd=12_000,
                        loan_months=1,
                    ),
                )
                await service.decide_deal(owner.id, deal["id"], accepted=True)
                assert player.organisation_id == owner.id
                assert player.loaned_to_organisation_id == borrower.id
                assert player.loan_ends_at is not None
                assert borrower.cash_balance_usd == 88_000

                player.loan_ends_at = player.loan_ends_at.replace(year=2000)
                await db.commit()
                overview = await service.overview(borrower.id)
                assert overview["roster_count"] == 0
                assert player.loaned_to_organisation_id is None
                assert player.organisation_id == owner.id
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_player_deal_requires_loan_duration():
    with pytest.raises(ValueError, match="duration"):
        PlayerDealCreate(player_id=1, deal_type="loan", amount_usd=1000)


def test_accepted_transfer_cannot_overdraw_buyer_and_offer_remains_pending():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                seller = Organisation(name="Seller FC", cash_balance_usd=0)
                buyer = Organisation(name="Buyer FC", cash_balance_usd=10)
                player = Player(
                    first_name="Noah",
                    last_name="Reed",
                    age=22,
                    nationality="England",
                    preferred_foot="Right",
                    current_ability=68,
                )
                db.add_all([seller, buyer, player])
                await db.flush()
                player.organisation_id = seller.id
                await open_transfer_window(db)
                service = OrganisationService(db)
                deal = await service.create_deal(
                    buyer.id,
                    PlayerDealCreate(player_id=player.id, deal_type="transfer", amount_usd=100),
                )

                with pytest.raises(ValueError, match="enough USD"):
                    await service.decide_deal(seller.id, deal["id"], accepted=True)

                await db.refresh(seller)
                await db.refresh(buyer)
                saved_deal = await db.get(PlayerDeal, deal["id"])
                transactions = (
                    await db.scalars(select(OrganisationTransaction))
                ).all()
                assert buyer.cash_balance_usd == 10
                assert seller.cash_balance_usd == 0
                assert saved_deal is not None
                assert saved_deal.status == "pending"
                assert transactions == []
        finally:
            await engine.dispose()

    asyncio.run(exercise())
