"""DB logic for shift posts."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.shift_post import ShiftPost


def create(
    db: Session,
    *,
    poster_user_id: int,
    kind: str,
    labor_type=None,
    scheduled_at=None,
    hours=None,
    location=None,
    booking_id=None,
    description: str = "",
) -> ShiftPost:
    post = ShiftPost(
        poster_user_id=poster_user_id,
        kind=kind,
        labor_type=labor_type,
        scheduled_at=scheduled_at,
        hours=hours,
        location=location,
        booking_id=booking_id,
        description=description,
        status="open",
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def get_by_id(db: Session, post_id: int) -> ShiftPost | None:
    return db.query(ShiftPost).filter(ShiftPost.id == post_id).first()


def list_open(db: Session, *, kind: str | None = None, labor_type: str | None = None, page: int = 1, page_size: int = 30):
    base = db.query(ShiftPost).filter(ShiftPost.status == "open")
    if kind:
        base = base.filter(ShiftPost.kind == kind)
    if labor_type:
        base = base.filter(ShiftPost.labor_type == labor_type)
    total = base.count()
    offset = (page - 1) * page_size
    rows = base.order_by(ShiftPost.created_at.desc()).offset(offset).limit(page_size).all()
    return rows, total


def list_for_poster(db: Session, user_id: int):
    return (
        db.query(ShiftPost)
        .filter(ShiftPost.poster_user_id == user_id)
        .order_by(ShiftPost.created_at.desc())
        .all()
    )


def claim(db: Session, post: ShiftPost, claimant_user_id: int) -> ShiftPost:
    post.status = "claimed"
    post.claimed_by_user_id = claimant_user_id
    post.claimed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(post)
    return post


def cancel(db: Session, post: ShiftPost) -> ShiftPost:
    post.status = "cancelled"
    db.commit()
    db.refresh(post)
    return post


def approve(db: Session, post: ShiftPost, approver_user_id: int) -> ShiftPost:
    post.status = "approved"
    post.approved_at = datetime.now(timezone.utc)
    post.approved_by_id = approver_user_id
    db.commit()
    db.refresh(post)
    return post


def reject_claim(db: Session, post: ShiftPost) -> ShiftPost:
    """Poster rejects a claim; post returns to open."""
    post.status = "open"
    post.claimed_by_user_id = None
    post.claimed_at = None
    db.commit()
    db.refresh(post)
    return post