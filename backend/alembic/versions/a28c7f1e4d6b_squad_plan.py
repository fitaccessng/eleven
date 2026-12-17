"""add persistent squad plans

Revision ID: a28c7f1e4d6b
Revises: f1c0d3a9b5e7
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a28c7f1e4d6b"
down_revision: Union[str, Sequence[str], None] = "f1c0d3a9b5e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if "squad_plans" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table(
            "squad_plans",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("organisation_id", sa.Integer(), nullable=False),
            sa.Column("formation", sa.String(length=20), nullable=False, server_default="4-3-3"),
            sa.Column("tactic", sa.String(length=30), nullable=False, server_default="balanced"),
            sa.Column("starting_player_ids", sa.JSON(), nullable=False),
            sa.Column("substitute_player_ids", sa.JSON(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("organisation_id"),
        )


def downgrade() -> None:
    if "squad_plans" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_table("squad_plans")
