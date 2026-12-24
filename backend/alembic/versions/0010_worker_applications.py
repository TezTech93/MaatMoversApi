"""worker applications + resume storage

Revision ID: 0010_worker_applications
Revises: 0009_shifts_feed
Create Date: 2026-12-16
"""
from alembic import op
import sqlalchemy as sa


revision = "0010_worker_applications"
down_revision = "0009_shifts_feed"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "worker_applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "mover_id",
            sa.Integer(),
            sa.ForeignKey("movers.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("answers_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("resume_filename", sa.String(255), nullable=True),
        sa.Column("resume_path", sa.String(500), nullable=True),
        sa.Column("resume_content_type", sa.String(64), nullable=True),
        sa.Column("resume_size_bytes", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="submitted"),
        sa.Column(
            "reviewed_by_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "status in ('submitted','approved','rejected')",
            name="ck_worker_applications_status",
        ),
    )
    op.create_index(
        "ix_worker_applications_status", "worker_applications", ["status"]
    )
    op.create_index(
        "ix_worker_applications_user", "worker_applications", ["user_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_worker_applications_user", table_name="worker_applications")
    op.drop_index("ix_worker_applications_status", table_name="worker_applications")
    op.drop_table("worker_applications")