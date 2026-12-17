"""Persist readable audit descriptions without removing audit history."""
from alembic import op
from sqlalchemy import Column, String, inspect

revision = '0003_audit_description'
down_revision = '0002_align_record_column_names'
branch_labels = None
depends_on = None

def upgrade():
    inspector = inspect(op.get_bind())
    if 'audit_logs' in inspector.get_table_names():
        columns = {c['name'] for c in inspector.get_columns('audit_logs')}
        if 'description' not in columns:
            op.add_column('audit_logs', Column('description', String(500), nullable=False, server_default=''))

def downgrade():
    # Retain audit data and schema on downgrade.
    pass
