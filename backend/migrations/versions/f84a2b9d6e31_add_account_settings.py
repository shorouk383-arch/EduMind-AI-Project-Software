"""add account settings metadata

Revision ID: f84a2b9d6e31
Revises: c3f9a75d21b4
"""
from alembic import op
import sqlalchemy as sa


revision = "f84a2b9d6e31"
down_revision = "c3f9a75d21b4"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("recovery_email", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("email_preferences", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("profile_preferences", sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("profile_preferences")
        batch_op.drop_column("email_preferences")
        batch_op.drop_column("recovery_email")
