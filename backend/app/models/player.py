from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Player(Base):
    __tablename__ = 'players'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    nationality: Mapped[str] = mapped_column(String(100), nullable=False)
    preferred_foot: Mapped[str] = mapped_column(String(10), nullable=False)
    current_ability: Mapped[int] = mapped_column(Integer, nullable=False)
    portrait_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    organisation_id: Mapped[int | None] = mapped_column(ForeignKey("organisations.id", ondelete="SET NULL"), nullable=True, index=True)
    loaned_to_organisation_id: Mapped[int | None] = mapped_column(
        ForeignKey("organisations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    loan_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reputation: Mapped[int] = mapped_column(Integer, default=50)
    contract_years: Mapped[int] = mapped_column(Integer, default=3)

    attributes: Mapped["PlayerAttribute | None"] = relationship(back_populates="player", uselist=False, cascade="all, delete-orphan")
    potential: Mapped["PlayerPotential | None"] = relationship(back_populates="player", uselist=False, cascade="all, delete-orphan")
    positions: Mapped[list["PlayerPosition"]] = relationship(back_populates="player", cascade="all, delete-orphan")
    styles: Mapped[list["PlayerStyle"]] = relationship(back_populates="player", cascade="all, delete-orphan")
    development: Mapped["PlayerDevelopment | None"] = relationship(back_populates="player", uselist=False, cascade="all, delete-orphan")
    history: Mapped[list["PlayerHistory"]] = relationship(back_populates="player", cascade="all, delete-orphan")
    career: Mapped["PlayerCareer | None"] = relationship(back_populates="player", uselist=False, cascade="all, delete-orphan")
    valuations: Mapped[list["PlayerValuation"]] = relationship(back_populates="player", cascade="all, delete-orphan")
