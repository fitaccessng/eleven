from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EngineBatchJob(Base):
    __tablename__ = 'engine_batch_jobs'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    started_by: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='queued')
    total_players: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_players: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    succeeded_players: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    skipped_players: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_player_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    skipped_details: Mapped[str] = mapped_column(Text, nullable=False, default='[]')
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
