from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Float as Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class OrganisationTransaction(Base):
    __tablename__ = "organisation_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    player_id: Mapped[int | None] = mapped_column(
        ForeignKey("players.id", ondelete="SET NULL"),
        nullable=True,
    )
    deal_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amount_usd: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    currency_used: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    exchange_rate: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    converted_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
