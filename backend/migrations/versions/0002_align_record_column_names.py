"""Align persisted record names while retaining existing rows."""
from alembic import op
from sqlalchemy import inspect

revision = '0002_align_record_column_names'
down_revision = '0001_initial_schema'
branch_labels = None
depends_on = None

def upgrade():
    inspector = inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if 'credit_assessments' in tables:
        columns = {c['name'] for c in inspector.get_columns('credit_assessments')}
        for old, new in [('applicant_features','applicant_data'),('predicted_class','prediction'),('risk_label','risk_category')]:
            if old in columns and new not in columns:
                op.alter_column('credit_assessments', old, new_column_name=new)
                columns.remove(old); columns.add(new)
    if 'audit_logs' in tables:
        columns = {c['name'] for c in inspector.get_columns('audit_logs')}
        if 'timestamp' in columns and 'created_at' not in columns:
            op.alter_column('audit_logs', 'timestamp', new_column_name='created_at')

def downgrade():
    # Column renames are intentionally not reversed to avoid breaking clients or data.
    pass
