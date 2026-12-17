from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ScoutingWindow(Base):
    __tablename__ = "scouting_windows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ScoutingWatchlist(Base):
    __tablename__ = "scouting_watchlist"
    __table_args__ = (
        UniqueConstraint("user_subject", "player_id", name="uq_scouting_watchlist_user_player"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_subject: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
