"""add persistent video uploads

Revision ID: b12c4c7d9e20
Revises: ea54508d14e1
"""
from alembic import op
import sqlalchemy as sa

revision = "b12c4c7d9e20"
down_revision = "ea54508d14e1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "video_uploads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=500), nullable=False, unique=True),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_video_uploads_user_id", "video_uploads", ["user_id"])


def downgrade():
    op.drop_index("ix_video_uploads_user_id", table_name="video_uploads")
    op.drop_table("video_uploads")
