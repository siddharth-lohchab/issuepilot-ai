"""Persist background import status."""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"

def upgrade():
    op.create_table(
        "import_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("repository_id", sa.Integer(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
    )

def downgrade():
    op.drop_table("import_jobs")
