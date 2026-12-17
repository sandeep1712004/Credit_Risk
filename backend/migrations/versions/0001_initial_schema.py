"""Create CrediScore tables without dropping existing data."""
from alembic import op
from app.models import Base
from app.database.connection import engine

revision = '0001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Metadata create_all is idempotent and preserves pre-existing tables and rows.
    Base.metadata.create_all(bind=engine, checkfirst=True)

def downgrade():
    # Intentionally retain user and assessment records on downgrade.
    pass
