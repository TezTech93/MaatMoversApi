"""DB logic for bookings."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.models.booking import Booking


def get_by_id(db: Session, booking_id: int) -> Booking | None:
    return (
        db.query(Booking)
        .options(joinedload(Booking.service))
        .filter(Booking.id == booking_id)
        .first()
    )


def list_for_client(db: Session, client_id: int):
    return (
        db.query(Booking)
        .options(joinedload(Booking.service))
        .filter(Booking.client_id == client_id)
        .order_by(Booking.created_at.desc())
        .all()
    )


def list_for_mover(db: Session, mover_id: int):
    return (
        db.query(Booking)
        .options(joinedload(Booking.service))
        .filter(Booking.mover_id == mover_id)
        .order_by(Booking.created_at.desc())
        .all()
    )


def list_pending_near(db: Session, *, lat: float, lng: float, radius_miles: int, worker_skills=None):
    """Pending bookings within radius. Labor bookings require a matching skill."""
    from app.managers.mover_manager import haversine_miles
    candidates = (
        db.query(Booking)
        .options(joinedload(Booking.service))
        .filter(Booking.status == "pending", Booking.mover_id.is_(None))
        .all()
    )
    skill_set = set(worker_skills or [])
    out = []
    for b in candidates:
        if b.labor_type and b.labor_type not in skill_set:
            continue
        d = haversine_miles(lat, lng, b.pickup_lat, b.pickup_lng)
        if d <= radius_miles:
            out.append((b, d))
    out.sort(key=lambda x: x[1])
    return out


def create(db: Session, **fields) -> Booking:
    b = Booking(**fields)
    db.add(b)
    db.commit()
    db.refresh(b)
    return b


def set_status(db: Session, booking: Booking, status: str) -> Booking:
    booking.status = status
    db.commit()
    db.refresh(booking)
    return booking


def assign_mover(db: Session, booking: Booking, mover_id: int) -> Booking:
    booking.mover_id = mover_id
    booking.status = "accepted"
    db.commit()
    db.refresh(booking)
    return booking


def cancel(db: Session, booking: Booking, reason: str) -> Booking:
    booking.status = "cancelled"
    booking.cancelled_at = datetime.now(timezone.utc)
    booking.cancellation_reason = reason
    db.commit()
    db.refresh(booking)
    return booking

def list_admin(
    db: Session,
    *,
    q: str | None = None,
    status: str | None = None,
    mover_id: int | None = None,
    client_id: int | None = None,
    page: int = 1,
    page_size: int = 25,
):
    """Admin list with filters and pagination. Returns (rows, total)."""
    base = db.query(Booking).options(joinedload(Booking.service))
    if status:
        base = base.filter(Booking.status == status)
    if mover_id:
        base = base.filter(Booking.mover_id == mover_id)
    if client_id:
        base = base.filter(Booking.client_id == client_id)
    if q:
        pattern = f"%{q.lower()}%"
        base = base.filter(
            (Booking.pickup_address.ilike(pattern))
            | (Booking.dropoff_address.ilike(pattern))
        )
    total = base.count()
    offset = (page - 1) * page_size
    rows = base.order_by(Booking.created_at.desc()).offset(offset).limit(page_size).all()
    return rows, total


def admin_update(db: Session, booking: Booking, **fields) -> Booking:
    for k, v in fields.items():
        setattr(booking, k, v)
    db.commit()
    db.refresh(booking)
    return booking


def force_cancel(db: Session, booking: Booking, reason: str) -> Booking:
    """Cancel without applying strike policy. Used by admin force-cancel."""
    booking.status = "cancelled"
    booking.cancelled_at = datetime.now(timezone.utc)
    booking.cancellation_reason = f"[admin] {reason}"
    db.commit()
    db.refresh(booking)
    return booking