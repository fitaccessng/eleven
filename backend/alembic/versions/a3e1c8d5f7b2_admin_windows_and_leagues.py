"""admin transfer windows, leagues and match scores

Revision ID: a3e1c8d5f7b2
Revises: f6b2d8e1c943
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'a3e1c8d5f7b2'
down_revision: Union[str, Sequence[str], None] = 'f6b2d8e1c943'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())

    if 'transfer_windows' not in tables:
        op.create_table(
            'transfer_windows',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('opens_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('closes_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('status', sa.String(length=20), nullable=False, server_default='scheduled'),
            sa.Column('created_by', sa.String(length=255), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'leagues' not in tables:
        op.create_table(
            'leagues',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('name', sa.String(length=100), nullable=False),
            sa.Column('city', sa.String(length=100), nullable=False),
            sa.Column('country', sa.String(length=100), nullable=False),
            sa.Column('season', sa.String(length=30), nullable=False, server_default='Pre-season'),
            sa.Column('status', sa.String(length=20), nullable=False, server_default='active'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    fixture_columns = {column['name'] for column in sa.inspect(bind).get_columns('match_fixtures')}
    with op.batch_alter_table('match_fixtures') as batch:
        if 'home_score' not in fixture_columns:
            batch.add_column(sa.Column('home_score', sa.Integer(), nullable=True))
        if 'away_score' not in fixture_columns:
            batch.add_column(sa.Column('away_score', sa.Integer(), nullable=True))
        if 'league_id' not in fixture_columns:
            batch.add_column(sa.Column('league_id', sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('match_fixtures') as batch:
        batch.drop_column('league_id')
        batch.drop_column('away_score')
        batch.drop_column('home_score')
    op.drop_table('leagues')
    op.drop_table('transfer_windows')
