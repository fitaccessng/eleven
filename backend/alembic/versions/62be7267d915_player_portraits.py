"""player_portraits

Revision ID: 62be7267d915
Revises: 33a01b749d3d
Create Date: 2026-12-16 01:23:51.144603

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '62be7267d915'
down_revision: Union[str, Sequence[str], None] = '33a01b749d3d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    columns = {row[1] for row in bind.execute(sa.text("PRAGMA table_info(players)")).all()}
    if 'portrait_url' not in columns:
        with op.batch_alter_table('players', schema=None) as batch_op:
            batch_op.add_column(sa.Column('portrait_url', sa.String(length=500), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('players', schema=None) as batch_op:
        batch_op.drop_column('portrait_url')
