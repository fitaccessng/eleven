"""add organisation cash, player deals and transaction history

Revision ID: b17d5c9e2a41
Revises: a28c7f1e4d6b
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b17d5c9e2a41"
down_revision: Union[str, Sequence[str], None] = "a28c7f1e4d6b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    organisation_columns = {
        column["name"] for column in sa.inspect(bind).get_columns("organisations")
    }
    if "cash_balance_eur" not in organisation_columns:
        op.add_column(
            "organisations",
            sa.Column("cash_balance_eur", sa.Integer(), nullable=False, server_default="0"),
        )

    player_columns = {
        column["name"] for column in sa.inspect(bind).get_columns("players")
    }
    if "loaned_to_organisation_id" not in player_columns:
        with op.batch_alter_table("players") as batch:
            batch.add_column(sa.Column("loaned_to_organisation_id", sa.Integer(), nullable=True))
            batch.add_column(sa.Column("loan_ends_at", sa.DateTime(timezone=True), nullable=True))
            batch.create_foreign_key(
                "fk_players_loaned_to_organisation_id_organisations",
                "organisations",
                ["loaned_to_organisation_id"],
                ["id"],
                ondelete="SET NULL",
            )
            batch.create_index(
                "ix_players_loaned_to_organisation_id",
                ["loaned_to_organisation_id"],
            )

    if "organisation_transactions" not in tables:
        op.create_table(
            "organisation_transactions",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("organisation_id", sa.Integer(), nullable=False),
            sa.Column("player_id", sa.Integer(), nullable=True),
            sa.Column("deal_id", sa.Integer(), nullable=True),
            sa.Column("amount_eur", sa.Integer(), nullable=False),
            sa.Column("category", sa.String(length=30), nullable=False),
            sa.Column("description", sa.String(length=200), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["organisation_id"], ["organisations.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_organisation_transactions_organisation_id",
            "organisation_transactions",
            ["organisation_id"],
        )

    if "player_deals" not in tables:
        op.create_table(
            "player_deals",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("player_id", sa.Integer(), nullable=False),
            sa.Column("buyer_organisation_id", sa.Integer(), nullable=False),
            sa.Column("seller_organisation_id", sa.Integer(), nullable=False),
            sa.Column("deal_type", sa.String(length=20), nullable=False),
            sa.Column("amount_eur", sa.Integer(), nullable=False),
            sa.Column("loan_months", sa.Integer(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("loan_ends_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["buyer_organisation_id"], ["organisations.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["player_id"], ["players.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["seller_organisation_id"], ["organisations.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_player_deals_player_id", "player_deals", ["player_id"])
        op.create_index(
            "ix_player_deals_buyer_organisation_id",
            "player_deals",
            ["buyer_organisation_id"],
        )
        op.create_index(
            "ix_player_deals_seller_organisation_id",
            "player_deals",
            ["seller_organisation_id"],
        )
        op.create_index("ix_player_deals_status", "player_deals", ["status"])


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "player_deals" in tables:
        op.drop_table("player_deals")
    if "organisation_transactions" in tables:
        op.drop_table("organisation_transactions")
    player_columns = {
        column["name"] for column in sa.inspect(bind).get_columns("players")
    }
    if "loaned_to_organisation_id" in player_columns:
        with op.batch_alter_table("players") as batch:
            batch.drop_index("ix_players_loaned_to_organisation_id")
            batch.drop_constraint(
                "fk_players_loaned_to_organisation_id_organisations",
                type_="foreignkey",
            )
            batch.drop_column("loan_ends_at")
            batch.drop_column("loaned_to_organisation_id")
    organisation_columns = {
        column["name"] for column in sa.inspect(bind).get_columns("organisations")
    }
    if "cash_balance_eur" in organisation_columns:
        op.drop_column("organisations", "cash_balance_eur")
