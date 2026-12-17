from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Organisation(Base):
    __tablename__ = 'organisations'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    reputation: Mapped[int] = mapped_column(Integer, default=20)
    level: Mapped[int] = mapped_column(Integer, default=1)
    scout_credits: Mapped[int] = mapped_column(Integer, default=20)
    cash_balance_usd: Mapped[int] = mapped_column(Integer, default=500_000_000, nullable=False)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    crest_data: Mapped[str | None] = mapped_column(Text, nullable=True)
    crest_style: Mapped[str] = mapped_column(String(30), default="shield-green", nullable=False)
