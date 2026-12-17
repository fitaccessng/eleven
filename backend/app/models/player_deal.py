from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Float as Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PlayerDeal(Base):
    __tablename__ = "player_deals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    buyer_organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    seller_organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    deal_type: Mapped[str] = mapped_column(String(20), nullable=False)
    amount_usd: Mapped[int] = mapped_column(Integer, nullable=False)
    currency_used: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    exchange_rate: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    converted_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    loan_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    loan_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    player: Mapped["Player"] = relationship()
