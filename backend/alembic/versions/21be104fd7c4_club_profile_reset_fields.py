"""club profile reset fields

Revision ID: 21be104fd7c4
Revises: 62be7267d915
Create Date: 2026-12-16 08:12:36.974259

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '21be104fd7c4'
down_revision: Union[str, Sequence[str], None] = '62be7267d915'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
