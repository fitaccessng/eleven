"""add immutable admin audit logs

Revision ID: f6b2d8e1c943
Revises: c9a6f2d1b8e4
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f6b2d8e1c943"
down_revision: Union[str, Sequence[str], None] = "c9a6f2d1b8e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if 'admin_audit_logs' not in tables:
        op.create_table(
            'admin_audit_logs',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('admin_subject', sa.String(255), nullable=False),
            sa.Column('action', sa.String(80), nullable=False),
            sa.Column('target_type', sa.String(80), nullable=False),
            sa.Column('target_id', sa.String(80), nullable=False),
            sa.Column('before_value', sa.Text(), nullable=True),
            sa.Column('after_value', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_admin_audit_logs_admin_subject', 'admin_audit_logs', ['admin_subject'])
        op.create_index('ix_admin_audit_logs_action', 'admin_audit_logs', ['action'])


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if 'admin_audit_logs' in tables:
        op.drop_table('admin_audit_logs')
