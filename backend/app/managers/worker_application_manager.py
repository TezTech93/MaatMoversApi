"""DB logic for worker applications."""
import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.worker_application import WorkerApplication


def get_by_id(db: Session, app_id: int) -> WorkerApplication | None:
    return db.query(WorkerApplication).filter(WorkerApplication.id == app_id).first()


def get_by_mover(db: Session, mover_id: int) -> WorkerApplication | None:
    return (
        db.query(WorkerApplication)
        .filter(WorkerApplication.mover_id == mover_id)
        .first()
    )


def create_or_update(
    db: Session,
    *,
    mover_id: int,
    user_id: int,
    answers: dict,
    resume_filename: str | None = None,
    resume_path: str | None = None,
    resume_content_type: str | None = None,
    resume_size_bytes: int | None = None,
) -> WorkerApplication:
    """Create a new application or reset an existing one for resubmission."""
    app = get_by_mover(db, mover_id)
    now = datetime.now(timezone.utc)

    if app is None:
        app = WorkerApplication(
            mover_id=mover_id,
            user_id=user_id,
            answers_json=json.dumps(answers),
            resume_filename=resume_filename,
            resume_path=resume_path,
            resume_content_type=resume_content_type,
            resume_size_bytes=resume_size_bytes,
            status="submitted",
            submitted_at=now,
        )
        db.add(app)
    else:
        app.answers_json = json.dumps(answers)
        if resume_path is not None:
            app.resume_filename = resume_filename
            app.resume_path = resume_path
            app.resume_content_type = resume_content_type
            app.resume_size_bytes = resume_size_bytes
        app.status = "submitted"
        app.submitted_at = now
        app.reviewed_by_id = None
        app.reviewed_at = None
        app.rejection_reason = None

    db.commit()
    db.refresh(app)
    return app


def approve(db: Session, app: WorkerApplication, approver_id: int) -> WorkerApplication:
    app.status = "approved"
    app.reviewed_by_id = approver_id
    app.reviewed_at = datetime.now(timezone.utc)
    app.rejection_reason = None
    db.commit()
    db.refresh(app)
    return app


def reject(
    db: Session, app: WorkerApplication, approver_id: int, reason: str
) -> WorkerApplication:
    app.status = "rejected"
    app.reviewed_by_id = approver_id
    app.reviewed_at = datetime.now(timezone.utc)
    app.rejection_reason = reason
    db.commit()
    db.refresh(app)
    return app


def list_admin(
    db: Session,
    *,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
):
    """Admin list. Returns (rows, total)."""
    base = db.query(WorkerApplication)
    if status:
        base = base.filter(WorkerApplication.status == status)
    total = base.count()
    offset = (page - 1) * page_size
    rows = (
        base.order_by(WorkerApplication.submitted_at.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )
    return rows, total