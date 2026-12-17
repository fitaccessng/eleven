from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PlayerPotential(Base):
    __tablename__ = 'player_potentials'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey('players.id', ondelete='CASCADE'), unique=True, nullable=False)
    true_potential: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_potential: Mapped[int] = mapped_column(Integer, nullable=False)
    development_curve: Mapped[str] = mapped_column(String(30), default='Standard')

    player: Mapped["Player"] = relationship(back_populates="potential")
