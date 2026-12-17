from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Player, ScoutingWatchlist, ScoutingWindow
from app.schemas.scouting import ScoutingWindowCreate


class ScoutingPeriodClosedError(ValueError):
    pass


class PlayerUnavailableError(ValueError):
    pass


class ScoutingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @classmethod
    def _window_data(cls, window: ScoutingWindow) -> dict[str, int | str]:
        return {
            "id": window.id,
            "starts_at": cls._utc(window.starts_at).isoformat(),
            "ends_at": cls._utc(window.ends_at).isoformat(),
        }

    async def window_status(self, now: datetime | None = None) -> dict:
        current_time = self._utc(now or datetime.now(timezone.utc))
        windows = (
            await self.db.execute(
                select(ScoutingWindow).order_by(ScoutingWindow.starts_at, ScoutingWindow.id)
            )
        ).scalars().all()
        active = next(
            (
                window for window in windows
                if self._utc(window.starts_at) <= current_time < self._utc(window.ends_at)
            ),
            None,
        )
        next_window = next(
            (
                window for window in windows
                if self._utc(window.starts_at) > current_time
            ),
            None,
        )
        return {
            "is_open": active is not None,
            "current_window": None if active is None else self._window_data(active),
            "next_window": None if next_window is None else self._window_data(next_window),
        }

    async def list_upcoming_windows(self, now: datetime | None = None) -> list[dict]:
        current_time = self._utc(now or datetime.now(timezone.utc))
        windows = (
            await self.db.execute(
                select(ScoutingWindow)
                .order_by(ScoutingWindow.starts_at, ScoutingWindow.id)
            )
        ).scalars().all()
        return [
            self._window_data(window)
            for window in windows
            if self._utc(window.ends_at) > current_time
        ]

    async def create_window(
        self,
        request: ScoutingWindowCreate,
        created_by: str,
    ) -> dict[str, int | str]:
        starts_at = self._utc(request.starts_at)
        ends_at = self._utc(request.ends_at)
        windows = (await self.db.execute(select(ScoutingWindow))).scalars().all()
        if any(
            starts_at < self._utc(window.ends_at)
            and ends_at > self._utc(window.starts_at)
            for window in windows
        ):
            raise ValueError("Scouting windows cannot overlap")

        window = ScoutingWindow(
            starts_at=starts_at,
            ends_at=ends_at,
            created_by=created_by,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(window)
        await self.db.commit()
        await self.db.refresh(window)
        return self._window_data(window)

    async def delete_window(self, window_id: int, now: datetime | None = None) -> None:
        current_time = self._utc(now or datetime.now(timezone.utc))
        window = await self.db.get(ScoutingWindow, window_id)
        if window is None:
            raise LookupError("Scouting window not found")
        if self._utc(window.starts_at) <= current_time < self._utc(window.ends_at):
            raise ValueError("An active scouting window cannot be removed")
        await self.db.delete(window)
        await self.db.commit()

    async def available_players(self, now: datetime | None = None) -> list[Player]:
        status = await self.window_status(now)
        if not status["is_open"]:
            raise ScoutingPeriodClosedError("The scouting period is closed")
        result = await self.db.execute(
            select(Player)
            .options(
                selectinload(Player.attributes),
                selectinload(Player.potential),
                selectinload(Player.positions),
                selectinload(Player.styles),
            )
            .order_by(Player.id)
        )
        return list(result.scalars().unique().all())

    async def watchlist(self, user_subject: str) -> list[Player]:
        result = await self.db.execute(
            select(Player)
            .join(ScoutingWatchlist, ScoutingWatchlist.player_id == Player.id)
            .options(
                selectinload(Player.attributes),
                selectinload(Player.potential),
                selectinload(Player.positions),
                selectinload(Player.styles),
            )
            .where(ScoutingWatchlist.user_subject == user_subject)
            .order_by(ScoutingWatchlist.added_at.desc(), Player.id)
        )
        return list(result.scalars().unique().all())

    async def add_to_watchlist(
        self,
        user_subject: str,
        player_id: int,
        now: datetime | None = None,
    ) -> Player:
        status = await self.window_status(now)
        if not status["is_open"]:
            raise ScoutingPeriodClosedError("The scouting period is closed")

        player = await self.db.scalar(
            select(Player)
            .options(
                selectinload(Player.attributes),
                selectinload(Player.potential),
                selectinload(Player.positions),
                selectinload(Player.styles),
            )
            .where(Player.id == player_id)
        )
        if player is None:
            raise PlayerUnavailableError("Player not found")

        existing = await self.db.scalar(
            select(ScoutingWatchlist.id).where(
                ScoutingWatchlist.user_subject == user_subject,
                ScoutingWatchlist.player_id == player_id,
            )
        )
        if existing is None:
            self.db.add(
                ScoutingWatchlist(
                    user_subject=user_subject,
                    player_id=player_id,
                    added_at=datetime.now(timezone.utc),
                )
            )
            await self.db.commit()
        return player

    async def remove_from_watchlist(self, user_subject: str, player_id: int) -> bool:
        result = await self.db.execute(
            delete(ScoutingWatchlist).where(
                ScoutingWatchlist.user_subject == user_subject,
                ScoutingWatchlist.player_id == player_id,
            )
        )
        await self.db.commit()
        return result.rowcount > 0
