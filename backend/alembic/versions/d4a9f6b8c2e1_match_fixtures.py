"""add match fixtures

Revision ID: d4a9f6b8c2e1
Revises: a6c8d4719f32
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d4a9f6b8c2e1"
down_revision: Union[str, Sequence[str], None] = "a6c8d4719f32"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "match_fixtures" not in tables:
        op.create_table(
            "match_fixtures",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("organisation_id", sa.Integer(), nullable=False),
            sa.Column("opponent_name", sa.String(length=100), nullable=False),
            sa.Column("kickoff_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="scheduled"),
            sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("match_fixtures")}
    if "ix_match_fixtures_organisation_id" not in indexes:
        op.create_index("ix_match_fixtures_organisation_id", "match_fixtures", ["organisation_id"])
    if "ix_match_fixtures_kickoff_at" not in indexes:
        op.create_index("ix_match_fixtures_kickoff_at", "match_fixtures", ["kickoff_at"])


def downgrade() -> None:
    bind = op.get_bind()
    if "match_fixtures" not in sa.inspect(bind).get_table_names():
        return
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes("match_fixtures")}
    if "ix_match_fixtures_kickoff_at" in indexes:
        op.drop_index("ix_match_fixtures_kickoff_at", table_name="match_fixtures")
    if "ix_match_fixtures_organisation_id" in indexes:
        op.drop_index("ix_match_fixtures_organisation_id", table_name="match_fixtures")
    op.drop_table("match_fixtures")
