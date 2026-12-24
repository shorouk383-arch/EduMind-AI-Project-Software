"""add subject and topic metadata to video uploads

Revision ID: d41a6e8f9b20
Revises: c3f9a75d21b4
"""
from alembic import op
import sqlalchemy as sa


revision = "d41a6e8f9b20"
down_revision = "c3f9a75d21b4"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("video_uploads") as batch_op:
        batch_op.add_column(sa.Column("subject_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("topic_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_video_uploads_subject_id", "subjects", ["subject_id"], ["id"], ondelete="SET NULL")
        batch_op.create_foreign_key("fk_video_uploads_topic_id", "topics", ["topic_id"], ["id"], ondelete="SET NULL")
        batch_op.create_index("ix_video_uploads_subject_id", ["subject_id"])
        batch_op.create_index("ix_video_uploads_topic_id", ["topic_id"])


def downgrade():
    with op.batch_alter_table("video_uploads") as batch_op:
        batch_op.drop_index("ix_video_uploads_topic_id")
        batch_op.drop_index("ix_video_uploads_subject_id")
        batch_op.drop_constraint("fk_video_uploads_topic_id", type_="foreignkey")
        batch_op.drop_constraint("fk_video_uploads_subject_id", type_="foreignkey")
        batch_op.drop_column("topic_id")
        batch_op.drop_column("subject_id")
