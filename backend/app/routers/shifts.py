"""Shift posts — workers offer availability or hand off accepted bookings."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_admin, require_approved_mover, require_mover
from app.core.serializers import serialize_shift_post
from app.managers import booking_manager, notification_manager, shift_post_manager
from app.models.user import User
from app.schemas.shift_post import (
    CancelShiftPostRequest,
    ClaimShiftPostRequest,
    CreateShiftPostRequest,
)


router = APIRouter(prefix="/shifts", tags=["shifts"])


def _serialize_with_usernames(db: Session, post) -> dict:
    from app.managers import user_manager

    poster = user_manager.get_by_id(db, post.poster_user_id)
    claimant = user_manager.get_by_id(db, post.claimed_by_user_id) if post.claimed_by_user_id else None
    return serialize_shift_post(
        post,
        poster_username=poster.username if poster else None,
        claimant_username=claimant.username if claimant else None,
    )


@router.get("")
def list_shifts(
    kind: str | None = None,
    labor_type: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    current_user: User = Depends(require_approved_mover),
    db: Session = Depends(get_db),
) -> dict:
    rows, total = shift_post_manager.list_open(
        db, kind=kind, labor_type=labor_type, page=page, page_size=page_size
    )
    return {
        "shifts": [_serialize_with_usernames(db, p) for p in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/mine")
def list_my_shifts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rows = shift_post_manager.list_for_poster(db, current_user.id)
    return {"shifts": [_serialize_with_usernames(db, p) for p in rows]}


@router.get("/{post_id}")
def get_shift(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    post = shift_post_manager.get_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Shift not found")
    return {"shift": _serialize_with_usernames(db, post)}


@router.post("", status_code=201)
def create_shift(
    payload: CreateShiftPostRequest,
    current_user: User = Depends(require_approved_mover),
    db: Session = Depends(get_db),
) -> dict:
    if current_user.is_blocked:
        raise HTTPException(status_code=403, detail="Account is blocked")

    if payload.kind == "cover":
        booking = booking_manager.get_by_id(db, payload.booking_id)
        if booking is None:
            raise HTTPException(status_code=404, detail="Booking not found")
        if booking.mover_id != current_user.mover.id:
            raise HTTPException(status_code=403, detail="You are not assigned to this booking")
        if booking.status not in ("accepted", "in_progress"):
            raise HTTPException(status_code=409, detail=f"Cannot trade a booking in status '{booking.status}'")

    post = shift_post_manager.create(
        db,
        poster_user_id=current_user.id,
        kind=payload.kind,
        labor_type=payload.labor_type,
        scheduled_at=payload.scheduled_at,
        hours=payload.hours,
        location=payload.location,
        booking_id=payload.booking_id,
        description=payload.description,
    )
    print(f"[shifts] post {post.id} created by {current_user.id} kind={post.kind}")
    return {"shift": _serialize_with_usernames(db, post)}


@router.post("/{post_id}/claim")
def claim_shift(
    post_id: int,
    payload: ClaimShiftPostRequest | None = None,
    current_user: User = Depends(require_approved_mover),
    db: Session = Depends(get_db),
) -> dict:
    post = shift_post_manager.get_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Shift not found")
    if post.poster_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot claim your own post")
    if post.status != "open":
        raise HTTPException(status_code=409, detail=f"Shift is {post.status}")
    if current_user.is_blocked:
        raise HTTPException(status_code=403, detail="Account is blocked")

    post = shift_post_manager.claim(db, post, current_user.id)

    try:
        notification_manager.create(
            db,
            user_id=post.poster_user_id,
            kind="shift_claimed",
            title="Someone wants your shift",
            body=f"{current_user.username} claimed your {'cover' if post.kind == 'cover' else 'availability'} post.",
            data={"shift_post_id": post.id},
        )
    except Exception as e:
        print(f"[shifts] notify claimant failed: {e}")

    return {"shift": _serialize_with_usernames(db, post)}


@router.post("/{post_id}/reject-claim")
def reject_claim(
    post_id: int,
    current_user: User = Depends(require_approved_mover),
    db: Session = Depends(get_db),
) -> dict:
    post = shift_post_manager.get_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Shift not found")
    if post.poster_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the poster can reject a claim")
    if post.status != "claimed":
        raise HTTPException(status_code=409, detail=f"Shift is {post.status}")
    post = shift_post_manager.reject_claim(db, post)
    return {"shift": _serialize_with_usernames(db, post)}


@router.post("/{post_id}/cancel")
def cancel_shift(
    post_id: int,
    payload: CancelShiftPostRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    post = shift_post_manager.get_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Shift not found")
    if post.poster_user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to cancel")
    if post.status in ("cancelled", "completed"):
        raise HTTPException(status_code=409, detail=f"Shift is {post.status}")
    post = shift_post_manager.cancel(db, post)
    return {"shift": _serialize_with_usernames(db, post)}


@router.post("/{post_id}/approve")
def approve_shift(
    post_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    post = shift_post_manager.get_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Shift not found")
    if post.status != "claimed":
        raise HTTPException(status_code=409, detail=f"Shift is {post.status}")
    if not post.claimed_by_user_id:
        raise HTTPException(status_code=409, detail="No claimant on this shift")

    # Transfer the booking if this is a cover post
    if post.kind == "cover" and post.booking_id:
        booking = booking_manager.get_by_id(db, post.booking_id)
        if booking is None:
            raise HTTPException(status_code=404, detail="Linked booking missing")
        claimant = None
        from app.managers import mover_manager, user_manager
        claimant = user_manager.get_by_id(db, post.claimed_by_user_id)
        if claimant is None or claimant.mover is None:
            raise HTTPException(status_code=409, detail="Claimant has no worker profile")
        booking.mover_id = claimant.mover.id
        db.commit()

        notification_manager.create(
            db,
            user_id=claimant.id,
            kind="shift_traded_to_you",
            title="You've taken over a shift",
            body=f"Booking #{booking.id} is now assigned to you.",
            data={"booking_id": booking.id, "shift_post_id": post.id},
        )
        notification_manager.create(
            db,
            user_id=post.poster_user_id,
            kind="shift_traded_away",
            title="Your shift was reassigned",
            body=f"Booking #{booking.id} is no longer assigned to you.",
            data={"booking_id": booking.id, "shift_post_id": post.id},
        )

    post = shift_post_manager.approve(db, post, current_user.id)
    print(f"[shifts] post {post.id} approved by admin {current_user.id}")
    return {"shift": _serialize_with_usernames(db, post)}