"""add mentor student manager types

Revision ID: 26_add_user_types
Revises: 25_32cf870a5458
Create Date: 2025-08-12 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '26_42cf870a5458'
down_revision = '25_32cf870a5458'
branch_labels = None
depends_on = None


def upgrade():
    # Add new enum values to usertypeenum
    op.execute("ALTER TYPE usertypeenum ADD VALUE IF NOT EXISTS 'mentor'")
    op.execute("ALTER TYPE usertypeenum ADD VALUE IF NOT EXISTS 'student'")
    op.execute("ALTER TYPE usertypeenum ADD VALUE IF NOT EXISTS 'manager'")


def downgrade():
    # Note: PostgreSQL doesn't support removing enum values directly
    # This would require recreating the enum type, which is complex
    # For now, we'll leave the values in place during downgrade
    pass
