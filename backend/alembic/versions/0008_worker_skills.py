"""worker skills + two new labor types

Revision ID: 0008_worker_skills
Revises: 0007_labor_fields
Create Date: 2026-12-02
"""
from alembic import op
import sqlalchemy as sa


revision = "0008_worker_skills"
down_revision = "0007_labor_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Extend labor_type whitelist with packing + appliance
    op.drop_constraint("ck_bookings_labor_type", "bookings", type_="check")
    op.create_check_constraint(
        "ck_bookings_labor_type",
        "bookings",
        "labor_type IS NULL OR labor_type IN ("
        "'loading','unloading','construction','general','heavy',"
        "'warehouse','material_handling','cleanup','event','furniture',"
        "'packing','appliance'"
        ")",
    )

    # Worker skills — JSON array of labor_type keys
    op.add_column("movers", sa.Column("skills", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("movers", "skills")

    op.drop_constraint("ck_bookings_labor_type", "bookings", type_="check")
    op.create_check_constraint(
        "ck_bookings_labor_type",
        "bookings",
        "labor_type IS NULL OR labor_type IN ("
        "'loading','unloading','construction','general','heavy',"
        "'warehouse','material_handling','cleanup','event','furniture'"
        ")",
    )