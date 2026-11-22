"""labor marketplace fields + guest booking token

Revision ID: 0007_labor_fields
Revises: 0006_admin_strikes
Create Date: 2026-11-21
"""
from alembic import op
import sqlalchemy as sa


revision = "0007_labor_fields"
down_revision = "0006_admin_strikes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("bookings", sa.Column("labor_type", sa.String(32), nullable=True))
    op.add_column("bookings", sa.Column("crew_size", sa.Integer(), nullable=True))
    op.add_column("bookings", sa.Column("hours", sa.Float(), nullable=True))
    op.add_column("bookings", sa.Column("site_instructions", sa.Text(), nullable=True))
    op.add_column("bookings", sa.Column("equipment_needed", sa.Text(), nullable=True))
    op.add_column("bookings", sa.Column("guest_email", sa.String(255), nullable=True))
    op.add_column("bookings", sa.Column("guest_phone", sa.String(32), nullable=True))
    op.add_column("bookings", sa.Column("confirmation_token", sa.String(64), nullable=True))

    op.create_index(
        "ix_bookings_confirmation_token",
        "bookings",
        ["confirmation_token"],
        unique=True,
    )
    op.create_index("ix_bookings_guest_email", "bookings", ["guest_email"])

    op.create_check_constraint(
        "ck_bookings_labor_type",
        "bookings",
        "labor_type IS NULL OR labor_type IN ("
        "'loading','unloading','construction','general','heavy',"
        "'warehouse','material_handling','cleanup','event','furniture'"
        ")",
    )


def downgrade() -> None:
    op.drop_constraint("ck_bookings_labor_type", "bookings", type_="check")
    op.drop_index("ix_bookings_guest_email", table_name="bookings")
    op.drop_index("ix_bookings_confirmation_token", table_name="bookings")
    for col in (
        "confirmation_token",
        "guest_phone",
        "guest_email",
        "equipment_needed",
        "site_instructions",
        "hours",
        "crew_size",
        "labor_type",
    ):
        op.drop_column("bookings", col)