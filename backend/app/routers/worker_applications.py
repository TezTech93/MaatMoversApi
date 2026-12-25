"""Worker application routes — submit, view own, download own resume."""
import json
import os
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_mover
from app.core.serializers import serialize_worker_application
from app.managers import mover_manager, worker_application_manager
from app.models.user import User


router = APIRouter(prefix="/workers", tags=["worker-applications"])


RESUME_DIR = os.getenv("RESUME_DIR", "uploads/resumes")
ALLOWED_CT = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
MAX_BYTES = 10 * 1024 * 1024  # 10 MB


@router.get("/application")
def get_my_application(
    current_user: User = Depends(require_mover),
    db: Session = Depends(get_db),
) -> dict:
    """Return the current worker's application, or null if none submitted."""
    app = worker_application_manager.get_by_mover(db, current_user.mover.id)
    if app is None:
        return {"application": None}
    return {
        "application": serialize_worker_application(
            app,
            applicant_username=current_user.username,
            applicant_email=current_user.email,
        )
    }


@router.post("/application")
async def submit_application(
    answers: str = Form(...),
    resume: UploadFile | None = File(None),
    current_user: User = Depends(require_mover),
    db: Session = Depends(get_db),
) -> dict:
    """Submit or resubmit a worker application (questionnaire + optional resume)."""
    if current_user.is_blocked:
        raise HTTPException(status_code=403, detail="Account is blocked")

    try:
        parsed = json.loads(answers)
        if not isinstance(parsed, dict) or not parsed:
            raise ValueError("empty")
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=400, detail="answers must be a non-empty JSON object"
        )

    resume_path = None
    resume_filename = None
    resume_content_type = None
    resume_size_bytes = None

    if resume is not None:
        if resume.content_type not in ALLOWED_CT:
            raise HTTPException(
                status_code=400,
                detail="Resume must be PDF or Word (.pdf, .doc, .docx)",
            )
        data = await resume.read()
        if len(data) > MAX_BYTES:
            raise HTTPException(
                status_code=400, detail="Resume must be under 10 MB"
            )
        if len(data) == 0:
            raise HTTPException(status_code=400, detail="Resume file is empty")

        os.makedirs(RESUME_DIR, exist_ok=True)
        ext = os.path.splitext(resume.filename or "")[1].lower()
        if ext not in (".pdf", ".doc", ".docx"):
            ext = ".bin"
        safe_name = f"{uuid.uuid4().hex}{ext}"
        resume_path = os.path.join(RESUME_DIR, safe_name)
        with open(resume_path, "wb") as f:
            f.write(data)
        resume_filename = resume.filename or f"resume{ext}"
        resume_content_type = resume.content_type
        resume_size_bytes = len(data)

    app = worker_application_manager.create_or_update(
        db,
        mover_id=current_user.mover.id,
        user_id=current_user.id,
        answers=parsed,
        resume_filename=resume_filename,
        resume_path=resume_path,
        resume_content_type=resume_content_type,
        resume_size_bytes=resume_size_bytes,
    )

    # Reset mover verification to pending when (re)submitting
    if current_user.mover.verification_status != "pending":
        mover_manager.set_verification(db, current_user.mover, "pending")

    print(
        f"[worker-app] submitted mover={current_user.mover.id} "
        f"user={current_user.id} has_resume={bool(resume_path)}"
    )

    return {
        "application": serialize_worker_application(
            app,
            applicant_username=current_user.username,
            applicant_email=current_user.email,
        )
    }


@router.get("/application/resume")
def download_own_resume(
    current_user: User = Depends(require_mover),
    db: Session = Depends(get_db),
):
    """Worker downloads their own uploaded resume."""
    app = worker_application_manager.get_by_mover(db, current_user.mover.id)
    if app is None or not app.resume_path:
        raise HTTPException(status_code=404, detail="No resume uploaded")
    if not os.path.exists(app.resume_path):
        raise HTTPException(status_code=404, detail="Resume file missing on disk")
    return FileResponse(
        app.resume_path,
        filename=app.resume_filename or "resume",
        media_type=app.resume_content_type or "application/octet-stream",
    )