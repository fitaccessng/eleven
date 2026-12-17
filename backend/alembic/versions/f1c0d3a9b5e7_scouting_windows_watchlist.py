"""add scouting windows and user watchlists

Revision ID: f1c0d3a9b5e7
Revises: d4a9f6b8c2e1
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f1c0d3a9b5e7"
down_revision: Union[str, Sequence[str], None] = "d4a9f6b8c2e1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "scouting_windows" not in tables:
        op.create_table(
            "scouting_windows",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_by", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
    window_indexes = {index["name"] for index in sa.inspect(bind).get_indexes("scouting_windows")}
    if "ix_scouting_windows_starts_at" not in window_indexes:
        op.create_index("ix_scouting_windows_starts_at", "scouting_windows", ["starts_at"])
    if "ix_scouting_windows_ends_at" not in window_indexes:
        op.create_index("ix_scouting_windows_ends_at", "scouting_windows", ["ends_at"])

    if "scouting_watchlist" not in tables:
        op.create_table(
            "scouting_watchlist",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_subject", sa.String(length=255), nullable=False),
            sa.Column("player_id", sa.Integer(), nullable=False),
            sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("user_subject", "player_id", name="uq_scouting_watchlist_user_player"),
        )
    watchlist_indexes = {index["name"] for index in sa.inspect(bind).get_indexes("scouting_watchlist")}
    if "ix_scouting_watchlist_user_subject" not in watchlist_indexes:
        op.create_index("ix_scouting_watchlist_user_subject", "scouting_watchlist", ["user_subject"])
    if "ix_scouting_watchlist_player_id" not in watchlist_indexes:
        op.create_index("ix_scouting_watchlist_player_id", "scouting_watchlist", ["player_id"])


def downgrade() -> None:
    op.drop_index("ix_scouting_watchlist_player_id", table_name="scouting_watchlist")
    op.drop_index("ix_scouting_watchlist_user_subject", table_name="scouting_watchlist")
    op.drop_table("scouting_watchlist")
    op.drop_index("ix_scouting_windows_ends_at", table_name="scouting_windows")
    op.drop_index("ix_scouting_windows_starts_at", table_name="scouting_windows")
    op.drop_table("scouting_windows")
