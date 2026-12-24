"""shift posts + feed posts

Revision ID: 0009_shifts_feed
Revises: 0008_worker_skills
Create Date: 2026-12-08
"""
from alembic import op
import sqlalchemy as sa


revision = "0009_shifts_feed"
down_revision = "0008_worker_skills"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "shift_posts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("poster_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("labor_type", sa.String(32), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hours", sa.Float(), nullable=True),
        sa.Column("location", sa.String(500), nullable=True),
        sa.Column("booking_id", sa.Integer(), sa.ForeignKey("bookings.id"), nullable=True),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(16), nullable=False, server_default="open"),
        sa.Column("claimed_by_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "kind in ('available','cover')", name="ck_shift_posts_kind"
        ),
        sa.CheckConstraint(
            "status in ('open','claimed','approved','cancelled','completed')",
            name="ck_shift_posts_status",
        ),
    )
    op.create_index("ix_shift_posts_poster", "shift_posts", ["poster_user_id"])
    op.create_index("ix_shift_posts_status", "shift_posts", ["status"])
    op.create_index("ix_shift_posts_kind", "shift_posts", ["kind"])
    op.create_index("ix_shift_posts_booking", "shift_posts", ["booking_id"])
    op.create_index("ix_shift_posts_claimant", "shift_posts", ["claimed_by_user_id"])

    op.create_table(
        "feed_posts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("author_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("tag", sa.String(32), nullable=True),
        sa.Column("is_hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("hidden_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("hidden_reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_feed_posts_author", "feed_posts", ["author_user_id"])
    op.create_index("ix_feed_posts_created", "feed_posts", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_feed_posts_created", table_name="feed_posts")
    op.drop_index("ix_feed_posts_author", table_name="feed_posts")
    op.drop_table("feed_posts")
    op.drop_index("ix_shift_posts_claimant", table_name="shift_posts")
    op.drop_index("ix_shift_posts_booking", table_name="shift_posts")
    op.drop_index("ix_shift_posts_kind", table_name="shift_posts")
    op.drop_index("ix_shift_posts_status", table_name="shift_posts")
    op.drop_index("ix_shift_posts_poster", table_name="shift_posts")
    op.drop_table("shift_posts")