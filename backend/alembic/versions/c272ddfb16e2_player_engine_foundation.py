"""player engine foundation

Revision ID: c272ddfb16e2
Revises:
Create Date: 2026-12-16 01:01:45.274198

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c272ddfb16e2'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('players', schema=None) as batch_op:
        batch_op.add_column(sa.Column('organisation_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('reputation', sa.Integer(), nullable=False, server_default='50'))
        batch_op.add_column(sa.Column('contract_years', sa.Integer(), nullable=False, server_default='3'))
        batch_op.create_index(op.f('ix_players_organisation_id'), ['organisation_id'], unique=False)
        batch_op.create_foreign_key(
            'fk_players_organisation_id_organisations',
            'organisations', ['organisation_id'], ['id'], ondelete='SET NULL',
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('players', schema=None) as batch_op:
        batch_op.drop_constraint('fk_players_organisation_id_organisations', type_='foreignkey')
        batch_op.drop_index(op.f('ix_players_organisation_id'))
        batch_op.drop_column('contract_years')
        batch_op.drop_column('reputation')
        batch_op.drop_column('organisation_id')
