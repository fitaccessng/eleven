import asyncio
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.player_population_service import (
    PlayerPopulationService,
    begin_portrait_generation,
    finish_portrait_generation,
    portrait_generation_snapshot,
)


class FullPopulationSession:
    async def scalar(self, statement):
        return 1500


def test_add_players_stops_at_1500_total():
    service = PlayerPopulationService(cast(AsyncSession, FullPopulationSession()))
    created = asyncio.run(service.add_players())

    assert created == 0


def test_portrait_generation_reports_running_job_and_rejects_duplicate():
    try:
        assert begin_portrait_generation("batch")
        assert not begin_portrait_generation("single")
        status = portrait_generation_snapshot()
        assert status["running"] is True
        assert status["job_type"] == "batch"
    finally:
        finish_portrait_generation()
