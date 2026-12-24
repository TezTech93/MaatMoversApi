"""Worker-posted shift offers and cover requests."""
from sqlalchemy import (
    CheckConstraint, Column, DateTime, Float, ForeignKey, Integer, String, Text,
)

from app.core.database import Base
from app.models.mixins import utcnow


class ShiftPost(Base):
    __tablename__ = "shift_posts"

    id = Column(Integer, primary_key=True)
    poster_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    kind = Column(String(16), nullable=False)  # 'available' | 'cover'
    labor_type = Column(String(32), nullable=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    hours = Column(Float, nullable=True)
    location = Column(String(500), nullable=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True, index=True)
    description = Column(Text, nullable=False, default="")
    status = Column(String(16), nullable=False, default="open")
    claimed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    claimed_at = Column(DateTime(timezone=True), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("kind in ('available','cover')", name="ck_shift_posts_kind"),
        CheckConstraint(
            "status in ('open','claimed','approved','cancelled','completed')",
            name="ck_shift_posts_status",
        ),
    )