"""club profile and password reset

Revision ID: a6c8d4719f32
Revises: 21be104fd7c4
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a6c8d4719f32"
down_revision: Union[str, Sequence[str], None] = "21be104fd7c4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    organisation_columns = {
        row[1] for row in bind.execute(sa.text("PRAGMA table_info(organisations)")).all()
    }
    with op.batch_alter_table("organisations") as batch:
        if "city" not in organisation_columns:
            batch.add_column(sa.Column("city", sa.String(100), nullable=True))
        if "country" not in organisation_columns:
            batch.add_column(sa.Column("country", sa.String(100), nullable=True))
        if "crest_data" not in organisation_columns:
            batch.add_column(sa.Column("crest_data", sa.Text(), nullable=True))
        if "crest_style" not in organisation_columns:
            batch.add_column(sa.Column("crest_style", sa.String(30), nullable=False, server_default="shield-green"))

    tables = set(sa.inspect(bind).get_table_names())
    if "password_reset_tokens" not in tables:
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("used_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("token_hash"),
        )
        op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_password_reset_tokens_user_id", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")
    with op.batch_alter_table("organisations") as batch:
        batch.drop_column("crest_style")
        batch.drop_column("crest_data")
        batch.drop_column("country")
        batch.drop_column("city")
