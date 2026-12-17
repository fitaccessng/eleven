"""global USD economy and user preferred currencies

Revision ID: c9a6f2d1b8e4
Revises: b17d5c9e2a41
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c9a6f2d1b8e4"
down_revision: Union[str, Sequence[str], None] = "b17d5c9e2a41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    user_columns = {column["name"] for column in sa.inspect(bind).get_columns("users")}
    if "preferred_currency" not in user_columns:
        with op.batch_alter_table("users") as batch:
            batch.add_column(sa.Column("preferred_currency", sa.String(3), nullable=False, server_default="USD"))

    organisation_columns = {column["name"] for column in sa.inspect(bind).get_columns("organisations")}
    if "cash_balance_usd" not in organisation_columns:
        with op.batch_alter_table("organisations") as batch:
            if "cash_balance_eur" in organisation_columns:
                batch.add_column(sa.Column("cash_balance_usd", sa.Integer(), nullable=False, server_default="0"))
                op.execute("UPDATE organisations SET cash_balance_usd = cash_balance_eur")

    transaction_columns = {column["name"] for column in sa.inspect(bind).get_columns("organisation_transactions")}
    if "amount_usd" not in transaction_columns:
        with op.batch_alter_table("organisation_transactions") as batch:
            batch.add_column(sa.Column("amount_usd", sa.Integer(), nullable=False, server_default="0"))
            batch.add_column(sa.Column("currency_used", sa.String(3), nullable=False, server_default="USD"))
            batch.add_column(sa.Column("exchange_rate", sa.Float(), nullable=False, server_default="1"))
            batch.add_column(sa.Column("converted_amount", sa.Float(), nullable=False, server_default="0"))
            if "amount_eur" in transaction_columns:
                op.execute("UPDATE organisation_transactions SET amount_usd = amount_eur, converted_amount = amount_eur")

    deal_columns = {column["name"] for column in sa.inspect(bind).get_columns("player_deals")}
    if "amount_usd" not in deal_columns:
        with op.batch_alter_table("player_deals") as batch:
            batch.add_column(sa.Column("amount_usd", sa.Integer(), nullable=False, server_default="0"))
            batch.add_column(sa.Column("currency_used", sa.String(3), nullable=False, server_default="USD"))
            batch.add_column(sa.Column("exchange_rate", sa.Float(), nullable=False, server_default="1"))
            batch.add_column(sa.Column("converted_amount", sa.Float(), nullable=False, server_default="0"))
            if "amount_eur" in deal_columns:
                op.execute("UPDATE player_deals SET amount_usd = amount_eur, converted_amount = amount_eur")


def downgrade() -> None:
    with op.batch_alter_table("player_deals") as batch:
        for name in ("converted_amount", "exchange_rate", "currency_used", "amount_usd"):
            batch.drop_column(name)
    with op.batch_alter_table("organisation_transactions") as batch:
        for name in ("converted_amount", "exchange_rate", "currency_used", "amount_usd"):
            batch.drop_column(name)
    with op.batch_alter_table("organisations") as batch:
        batch.drop_column("cash_balance_usd")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("preferred_currency")
