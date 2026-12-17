from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PlayerAttribute(Base):
    __tablename__ = 'player_attributes'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey('players.id', ondelete='CASCADE'), unique=True, nullable=False)
    passing: Mapped[int] = mapped_column(Integer, default=1)
    shooting: Mapped[int] = mapped_column(Integer, default=1)
    dribbling: Mapped[int] = mapped_column(Integer, default=1)
    defending: Mapped[int] = mapped_column(Integer, default=1)
    physicality: Mapped[int] = mapped_column(Integer, default=1)
    pace: Mapped[int] = mapped_column(Integer, default=1)
    stamina: Mapped[int] = mapped_column(Integer, default=1)
    strength: Mapped[int] = mapped_column(Integer, default=1)
    vision: Mapped[int] = mapped_column(Integer, default=1)
    composure: Mapped[int] = mapped_column(Integer, default=1)
    first_touch: Mapped[int] = mapped_column(Integer, default=1)
    heading: Mapped[int] = mapped_column(Integer, default=1)
    goalkeeping: Mapped[int] = mapped_column(Integer, default=1)
    goalkeeping_handling: Mapped[int] = mapped_column(Integer, default=1)
    goalkeeping_reflexes: Mapped[int] = mapped_column(Integer, default=1)

    player: Mapped["Player"] = relationship(back_populates="attributes")
