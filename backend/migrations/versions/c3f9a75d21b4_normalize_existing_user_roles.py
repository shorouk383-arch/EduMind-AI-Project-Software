"""normalize existing user roles

Revision ID: c3f9a75d21b4
Revises: b12c4c7d9e20
"""
from alembic import op


revision = "c3f9a75d21b4"
down_revision = "b12c4c7d9e20"
branch_labels = None
depends_on = None


def upgrade():
    # Existing admin and teacher accounts keep their permissions. Any legacy,
    # missing, or unrecognized non-admin role becomes the safe default: student.
    op.execute("""
        UPDATE users
        SET role = CASE
            WHEN lower(role) = 'admin' THEN 'admin'
            WHEN lower(role) = 'teacher' THEN 'teacher'
            ELSE 'student'
        END
    """)


def downgrade():
    # Role normalization is intentionally not reversed: the previous values
    # were legacy or unrecognized and cannot be safely reconstructed.
    pass
