from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PlayerStyle(Base):
    __tablename__ = 'player_styles'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey('players.id', ondelete='CASCADE'), nullable=False)
    style: Mapped[str] = mapped_column(String(100), nullable=False)
    suitability: Mapped[int] = mapped_column(Integer, nullable=False)

    player: Mapped["Player"] = relationship(back_populates="styles")
