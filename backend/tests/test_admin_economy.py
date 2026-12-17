import asyncio

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes.system import admin_economy, admin_economy_adjust
from app.models import (
    AdminAuditLog,
    Base,
    Organisation,
    OrganisationTransaction,
)


def test_admin_economy_adjustment_updates_balances_and_records_audit():
    async def exercise():
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                club = Organisation(
                    name='Northside FC',
                    cash_balance_usd=5_000_000,
                    scout_credits=250,
                )
                db.add(club)
                await db.commit()
                await db.refresh(club)

                result = await admin_economy_adjust(
                    {
                        'organisation_id': club.id,
                        'cash_delta_usd': 20_000,
                        'scout_credit_delta': -25,
                        'reason': 'Season award correction',
                    },
                    db,
                    {'subject': 'admin-1'},
                )

                assert result['cash_balance_usd'] == 5_020_000
                assert result['scout_credits'] == 225
                transactions = (
                    await db.scalars(select(OrganisationTransaction))
                ).all()
                audit = (await db.scalars(select(AdminAuditLog))).one()
                assert len(transactions) == 1
                assert transactions[0].amount_usd == 20_000
                assert 'Season award correction' in transactions[0].description
                assert audit.action == 'economy_adjustment'
                assert 'scout_credit_delta=-25' in audit.after_value
                economy = await admin_economy(db, {'subject': 'admin-1'})
                assert economy['organisations'][0]['name'] == 'Northside FC'
                assert economy['organisations'][0]['city'] is None
                assert economy['organisations'][0]['country'] is None

                with pytest.raises(HTTPException) as error:
                    await admin_economy_adjust(
                        {
                            'organisation_id': club.id,
                            'cash_delta_usd': -6_000_000,
                            'reason': 'Invalid negative balance',
                        },
                        db,
                        {'subject': 'admin-1'},
                    )
                assert error.value.status_code == 409
                await db.refresh(club)
                assert club.cash_balance_usd == 5_020_000
                assert len((await db.scalars(select(OrganisationTransaction))).all()) == 1
        finally:
            await engine.dispose()

    asyncio.run(exercise())
