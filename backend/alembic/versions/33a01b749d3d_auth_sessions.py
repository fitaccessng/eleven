"""auth_sessions

Revision ID: 33a01b749d3d
Revises: c272ddfb16e2
Create Date: 2026-12-16 01:18:12.444942

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '33a01b749d3d'
down_revision: Union[str, Sequence[str], None] = 'c272ddfb16e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    user_columns = {row[1] for row in bind.execute(sa.text("PRAGMA table_info(users)")).all()}
    with op.batch_alter_table('users', schema=None) as batch_op:
        if 'email' not in user_columns:
            batch_op.add_column(sa.Column('email', sa.String(length=320), nullable=False, server_default=''))
            batch_op.create_unique_constraint('uq_users_email', ['email'])
        if 'password_hash' not in user_columns:
            batch_op.add_column(sa.Column('password_hash', sa.String(length=255), nullable=False, server_default=''))

    auth_table_exists = bind.execute(sa.text("SELECT name FROM sqlite_master WHERE type='table' AND name='auth_sessions'")).first() is not None
    if not auth_table_exists:
        op.create_table(
            'auth_sessions',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('token', sa.String(length=128), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('expires_at', sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )
    op.create_index(op.f('ix_auth_sessions_token'), 'auth_sessions', ['token'], unique=True)
    op.create_index(op.f('ix_auth_sessions_user_id'), 'auth_sessions', ['user_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_auth_sessions_user_id'), table_name='auth_sessions')
    op.drop_index(op.f('ix_auth_sessions_token'), table_name='auth_sessions')
    op.drop_table('auth_sessions')
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_constraint('uq_users_email', type_='unique')
        batch_op.drop_column('password_hash')
        batch_op.drop_column('email')
