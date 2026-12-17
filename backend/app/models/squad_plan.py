from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SquadPlan(Base):
    __tablename__ = "squad_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    formation: Mapped[str] = mapped_column(String(20), nullable=False, default="4-3-3")
    tactic: Mapped[str] = mapped_column(String(30), nullable=False, default="balanced")
    starting_player_ids: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    substitute_player_ids: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
