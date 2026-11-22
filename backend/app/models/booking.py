"""Booking model."""
from sqlalchemy import (
    CheckConstraint, Column, DateTime, Float, ForeignKey, Integer, String, Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.mixins import utcnow


class Booking(Base):
    """A move or labor shift requested by a client or guest."""

    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True, index=True)
    mover_id = Column(Integer, ForeignKey("movers.id"), nullable=True, index=True)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)

    status = Column(String(16), nullable=False, default="draft")
    pickup_address = Column(String(500), nullable=True)
    pickup_lat = Column(Float, nullable=True)
    pickup_lng = Column(Float, nullable=True)
    dropoff_address = Column(String(500), nullable=True)
    dropoff_lat = Column(Float, nullable=True)
    dropoff_lng = Column(Float, nullable=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=True)

    distance_miles = Column(Float, nullable=True)
    total_cents = Column(Integer, nullable=True)
    deposit_cents = Column(Integer, nullable=False, default=1000)

    # ── Labor marketplace (all nullable) ────────────────────
    labor_type = Column(String(32), nullable=True)
    crew_size = Column(Integer, nullable=True)
    hours = Column(Float, nullable=True)
    site_instructions = Column(Text, nullable=True)
    equipment_needed = Column(Text, nullable=True)
    guest_email = Column(String(255), nullable=True, index=True)
    guest_phone = Column(String(32), nullable=True)
    confirmation_token = Column(String(64), nullable=True, unique=True, index=True)

    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    cancellation_reason = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    service = relationship("Service")
    client = relationship("Client")
    mover = relationship("Mover")

    __table_args__ = (
        CheckConstraint(
            "status in ('draft','pending','accepted','in_progress','completed','cancelled','refunded')",
            name="ck_bookings_status",
        ),
        CheckConstraint(
            "labor_type IS NULL OR labor_type IN ("
            "'loading','unloading','construction','general','heavy',"
            "'warehouse','material_handling','cleanup','event','furniture'"
            ")",
            name="ck_bookings_labor_type",
        ),
    )