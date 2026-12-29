"""Track membership in the most recent import."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"

def upgrade():
    op.add_column("issues", sa.Column("in_snapshot", sa.Boolean(), nullable=False, server_default=sa.true()))

def downgrade():
    op.drop_column("issues", "in_snapshot")
