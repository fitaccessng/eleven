import asyncio

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes.auth import register
from app.models import Base, Organisation, User
from app.schemas.auth import RegisterRequest
from app.services.auth_service import AuthService


def test_registration_conflict_is_specific_and_invalid_crest_is_not_a_conflict():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                db.add(User(
                    subject="existing@example.test",
                    email="existing@example.test",
                    password_hash="existing-hash",
                    role="admin",
                ))
                await db.commit()

                with pytest.raises(HTTPException) as duplicate:
                    await register(RegisterRequest(
                        email="existing@example.test",
                        password="password-123",
                        club_name="Existing Club",
                        city="London",
                        country="England",
                    ), db)
                assert duplicate.value.status_code == 409
                assert duplicate.value.detail == "An account already exists for this email"

                with pytest.raises(HTTPException) as invalid_crest:
                    await register(RegisterRequest(
                        email="new@example.test",
                        password="password-123",
                        club_name="New Club",
                        city="Lagos",
                        country="Nigeria",
                        crest_data="data:image/png;base64,invalid",
                    ), db)
                assert invalid_crest.value.status_code == 422
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_new_club_starts_with_game_economy_and_random_reputation():
    async def exercise():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                for index in range(12):
                    user, _ = await AuthService(db).register(
                        email=f"club-{index}@example.test",
                        password="safe-test-password",
                        club_name=f"Club {index}",
                        city="Lagos",
                        country="Nigeria",
                    )
                    organisation = await db.get(Organisation, user.organisation_id)
                    assert organisation is not None
                    assert organisation.cash_balance_usd == 500_000_000
                    assert organisation.scout_credits == 20
                    assert organisation.reputation in {20, 25}
        finally:
            await engine.dispose()

    asyncio.run(exercise())
