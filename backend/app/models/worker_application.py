"""Worker application — questionnaire + resume submission for approval."""
from sqlalchemy import (
    CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text,
)

from app.core.database import Base
from app.models.mixins import utcnow


class WorkerApplication(Base):
    __tablename__ = "worker_applications"

    id = Column(Integer, primary_key=True)
    mover_id = Column(
        Integer,
        ForeignKey("movers.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    answers_json = Column(Text, nullable=False, default="{}")
    resume_filename = Column(String(255), nullable=True)
    resume_path = Column(String(500), nullable=True)
    resume_content_type = Column(String(64), nullable=True)
    resume_size_bytes = Column(Integer, nullable=True)
    status = Column(String(16), nullable=False, default="submitted")
    reviewed_by_id = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint(
            "status in ('submitted','approved','rejected')",
            name="ck_worker_applications_status",
        ),
    )