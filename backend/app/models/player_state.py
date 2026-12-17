from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PlayerDevelopment(Base):
    __tablename__ = "player_development"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), unique=True, nullable=False)
    fitness: Mapped[int] = mapped_column(Integer, default=100)
    fatigue: Mapped[int] = mapped_column(Integer, default=0)
    morale: Mapped[int] = mapped_column(Integer, default=50)
    confidence: Mapped[int] = mapped_column(Integer, default=50)
    form: Mapped[int] = mapped_column(Integer, default=50)
    professionalism: Mapped[int] = mapped_column(Integer, default=50)
    determination: Mapped[int] = mapped_column(Integer, default=50)
    injury_days_remaining: Mapped[int] = mapped_column(Integer, default=0)
    injury_severity: Mapped[str] = mapped_column(String(20), default="None")
    return_to_training: Mapped[bool] = mapped_column(Boolean, default=True)
    return_to_match: Mapped[bool] = mapped_column(Boolean, default=True)

    player: Mapped["Player"] = relationship(back_populates="development")


class PlayerHistory(Base):
    __tablename__ = "player_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    season: Mapped[str | None] = mapped_column(String(20), nullable=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False, default="{}")

    player: Mapped["Player"] = relationship(back_populates="history")


class PlayerCareer(Base):
    __tablename__ = "player_careers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), unique=True, nullable=False)
    appearances: Mapped[int] = mapped_column(Integer, default=0)
    goals: Mapped[int] = mapped_column(Integer, default=0)
    assists: Mapped[int] = mapped_column(Integer, default=0)
    awards: Mapped[str] = mapped_column(Text, default="[]")
    achievements: Mapped[str] = mapped_column(Text, default="[]")
    clubs: Mapped[str] = mapped_column(Text, default="[]")
    retired: Mapped[bool] = mapped_column(Boolean, default=False)

    player: Mapped["Player"] = relationship(back_populates="career")


class PlayerValuation(Base):
    __tablename__ = "player_valuations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True)
    market_value: Mapped[int] = mapped_column(Integer, nullable=False)
    season: Mapped[str | None] = mapped_column(String(20), nullable=True)

    player: Mapped["Player"] = relationship(back_populates="valuations")
