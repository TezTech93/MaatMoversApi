"""Booking routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_client, require_mover
from app.core.serializers import serialize_booking
from app.managers import (
    booking_manager,
    mover_manager,
    notification_manager,
    service_manager,
    strike_manager,
    payment_manager
)
from app.models.user import User
from app.schemas.booking import CancelBookingRequest, CreateBookingRequest


router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", status_code=201)
def create_booking(
    payload: CreateBookingRequest,
    current_user: User = Depends(require_client),
    db: Session = Depends(get_db),
) -> dict:
    """Create a draft booking. Price is computed from the service and pickup→dropoff distance."""
    if current_user.is_blocked:
        raise HTTPException(status_code=403, detail="Account is blocked")
    service = service_manager.get_by_id(db, payload.service_id)
    if service is None or not service.is_active:
        raise HTTPException(status_code=404, detail="Service not available")
    distance = mover_manager.haversine_miles(
        payload.pickup_lat, payload.pickup_lng,
        payload.dropoff_lat, payload.dropoff_lng,
    )
    total = service.base_price_cents + int(round(service.per_mile_cents * distance))
    booking = booking_manager.create(
        db,
        client_id=current_user.client.id,
        service_id=service.id,
        status="draft",
        pickup_address=payload.pickup_address,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        dropoff_address=payload.dropoff_address,
        dropoff_lat=payload.dropoff_lat,
        dropoff_lng=payload.dropoff_lng,
        scheduled_at=payload.scheduled_at,
        distance_miles=round(distance, 2),
        total_cents=total,
        deposit_cents=1000,
    )
    booking = booking_manager.get_by_id(db, booking.id)
    return {"booking": serialize_booking(booking)}


@router.post("/{booking_id}/confirm")
def confirm_booking(
    booking_id: int,
    current_user: User = Depends(require_client),
    db: Session = Depends(get_db),
) -> dict:
    """Create a Stripe Checkout Session for the deposit. Booking stays draft until paid."""
    from app.routers.payments import _create_deposit_checkout

    if current_user.is_blocked:
        raise HTTPException(status_code=403, detail="Account is blocked")
    booking = booking_manager.get_by_id(db, booking_id)
    if booking is None or booking.client_id != current_user.client.id:
        raise HTTPException(status_code=404, detail="Booking not found")
    result = _create_deposit_checkout(
        booking=booking, current_user=current_user, db=db
    )
    return {
        "booking": serialize_booking(result["booking"]),
        "checkout_url": result["checkout_url"],
        "reused": result["reused"],
    }


@router.get("")
def list_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Role-aware listing: clients see their bookings, movers see theirs."""
    if current_user.client is not None:
        return {"bookings": [serialize_booking(b) for b in booking_manager.list_for_client(db, current_user.client.id)]}
    if current_user.mover is not None:
        return {"bookings": [serialize_booking(b) for b in booking_manager.list_for_mover(db, current_user.mover.id)]}
    return {"bookings": []}


@router.get("/{booking_id}")
def get_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Fetch a booking. Visible to owning client, assigned mover, pending movers, or admin."""
    booking = booking_manager.get_by_id(db, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    is_client_owner = current_user.client and booking.client_id == current_user.client.id
    is_assigned_mover = current_user.mover and booking.mover_id == current_user.mover.id
    is_pending = booking.status == "pending" and booking.mover_id is None and current_user.mover
    if not (is_client_owner or is_assigned_mover or is_pending or current_user.role == "admin"):
        raise HTTPException(status_code=403, detail="Not authorized to view this booking")
    return {"booking": serialize_booking(booking)}


@router.get("/{booking_id}/cancel-preview")
def cancel_preview(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Preview the strike impact of cancelling this booking. Read-only."""
    booking = booking_manager.get_by_id(db, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    is_client_owner = current_user.client and booking.client_id == current_user.client.id
    is_assigned_mover = current_user.mover and booking.mover_id == current_user.mover.id
    if not (is_client_owner or is_assigned_mover or current_user.role == "admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    preview = strike_manager.evaluate_cancellation(
        db, booking=booking, canceller=current_user
    )
    return {"preview": preview}


@router.post("/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    payload: CancelBookingRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Cancel a booking. Applies strike policy, refunds deposits when warranted, notifies the counterparty."""
    booking = booking_manager.get_by_id(db, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    is_client_owner = current_user.client and booking.client_id == current_user.client.id
    is_assigned_mover = current_user.mover and booking.mover_id == current_user.mover.id
    is_admin = current_user.role == "admin"
    if not (is_client_owner or is_assigned_mover or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized to cancel this booking")
    if booking.status in ("completed", "cancelled", "refunded"):
        raise HTTPException(
            status_code=409, detail=f"Cannot cancel booking in status '{booking.status}'"
        )

    reason = (payload.reason if payload else None) or "No reason provided"
    strike_result = strike_manager.apply_cancellation_strike(
        db, booking=booking, canceller=current_user, reason=reason
    )
    booking = booking_manager.cancel(db, booking, reason)

    # Refund policy: refund deposit when the client is not at fault.
    refund_result = None
    deposit_paid = payment_manager.deposit_succeeded_for_booking(db, booking.id) is not None
    if deposit_paid:
        should_refund = False
        if is_admin:
            should_refund = True
        elif is_assigned_mover:
            should_refund = True
        elif is_client_owner:
            should_refund = not strike_result["strike_issued"]
        if should_refund:
            from app.routers.payments import refund_deposit_for_booking

            refund_result = refund_deposit_for_booking(db, booking, initiated_by="auto")
            print(f"[bookings] auto-refund for booking {booking.id}: {refund_result}")

    try:
        if is_client_owner and booking.mover_id and booking.mover:
            notification_manager.create(
                db,
                user_id=booking.mover.user_id,
                kind="booking_cancelled",
                title="Booking cancelled by client",
                body=f"Booking #{booking.id} was cancelled by the client.",
                data={"booking_id": booking.id},
            )
        elif is_assigned_mover and booking.client:
            notification_manager.create(
                db,
                user_id=booking.client.user_id,
                kind="booking_cancelled",
                title="Booking cancelled by mover",
                body=f"Booking #{booking.id} was cancelled by the mover.",
                data={"booking_id": booking.id},
            )
    except Exception as e:
        print(f"[bookings] notify-on-cancel failed: {e}")

    return {
        "booking": serialize_booking(booking),
        "strike": strike_result,
        "refund": refund_result,
    }

import secrets
from app.schemas.booking import (
    CreateLaborBookingRequest,
    CreateGuestLaborBookingRequest,
)


@router.post("/labor", status_code=201)
def create_labor_booking(
    payload: CreateLaborBookingRequest,
    current_user: User = Depends(require_client),
    db: Session = Depends(get_db),
) -> dict:
    """Client: create a labor-only booking (no route). Status starts as pending."""
    if current_user.is_blocked:
        raise HTTPException(status_code=403, detail="Account is blocked")

    booking = booking_manager.create(
        db,
        client_id=current_user.client.id,
        service_id=payload.service_id,
        status="pending",
        labor_type=payload.labor_type,
        crew_size=payload.crew_size,
        hours=payload.hours,
        site_instructions=payload.site_instructions,
        equipment_needed=payload.equipment_needed,
        pickup_address=payload.site_address,
        pickup_lat=payload.site_lat,
        pickup_lng=payload.site_lng,
        scheduled_at=payload.scheduled_at,
        total_cents=0,
        deposit_cents=0,
    )
    booking = booking_manager.get_by_id(db, booking.id)

    # Notify matching movers
    if payload.site_lat is not None and payload.site_lng is not None:
        matches = mover_manager.find_available(
            db, lat=payload.site_lat, lng=payload.site_lng, radius_miles=25,
            required_skill=payload.labor_type,
        )
        for mover, _ in matches:
            notification_manager.create(
                db,
                user_id=mover.user_id,
                kind="booking_pending",
                title="New labor shift near you",
                body=f"{payload.crew_size} worker(s) · {payload.hours}h · {payload.labor_type}",
                data={"booking_id": booking.id},
            )

    return {"booking": serialize_booking(booking)}


@router.post("/guest", status_code=201)
def create_guest_booking(
    payload: CreateGuestLaborBookingRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Public: guest labor booking. Returns a private confirmation token."""
    token = secrets.token_urlsafe(32)

    booking = booking_manager.create(
        db,
        client_id=None,
        service_id=None,
        status="pending",
        labor_type=payload.labor_type,
        crew_size=payload.crew_size,
        hours=payload.hours,
        site_instructions=payload.site_instructions,
        equipment_needed=payload.equipment_needed,
        guest_email=str(payload.guest_email),
        guest_phone=payload.guest_phone,
        confirmation_token=token,
        pickup_address=payload.site_address,
        pickup_lat=payload.site_lat,
        pickup_lng=payload.site_lng,
        scheduled_at=payload.scheduled_at,
        total_cents=0,
        deposit_cents=0,
    )
    booking = booking_manager.get_by_id(db, booking.id)

    # Notify matching movers
    if payload.site_lat is not None and payload.site_lng is not None:
        matches = mover_manager.find_available(
            db, lat=payload.site_lat, lng=payload.site_lng, radius_miles=25
        )
        for mover, _ in matches:
            notification_manager.create(
                db,
                user_id=mover.user_id,
                kind="booking_pending",
                title="New labor shift near you",
                body=f"{payload.crew_size} worker(s) · {payload.hours}h · {payload.labor_type}",
                data={"booking_id": booking.id},
            )

    print(f"[bookings] guest booking {booking.id} created token={token[:8]}…")
    return {
        "booking": serialize_booking(booking),
        "confirmation_token": token,
        "confirmation_url": f"/bookings/guest/{token}",
    }


@router.get("/guest/{token}")
def get_guest_booking(token: str, db: Session = Depends(get_db)) -> dict:
    """Public: fetch a booking by its private confirmation token."""
    booking = (
        db.query(Booking)
        .filter(Booking.confirmation_token == token)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return {"booking": serialize_booking(booking)}

@router.post("/{booking_id}/complete")
def complete_booking(
    booking_id: int,
    current_user: User = Depends(require_mover),
    db: Session = Depends(get_db),
) -> dict:
    """Mover marks the booking complete. Phase 5 will trigger final payment."""
    booking = booking_manager.get_by_id(db, booking_id)
    if booking is None or booking.mover_id != current_user.mover.id:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status not in ("accepted", "in_progress"):
        raise HTTPException(status_code=409, detail=f"Cannot complete booking in status '{booking.status}'")
    booking = booking_manager.set_status(db, booking, "completed")
    if booking.client_id:
        notification_manager.create(
            db,
            user_id=booking.client.user_id,
            kind="booking_completed",
            title="Move completed",
            body=f"Your move #{booking.id} is complete.",
            data={"booking_id": booking.id},
        )
    return {"booking": serialize_booking(booking)}


@router.get("/{booking_id}/transactions")
def list_transactions(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return the transaction ledger for a booking. Populated by Stripe webhooks in Phase 5."""
    booking = booking_manager.get_by_id(db, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    is_client_owner = current_user.client and booking.client_id == current_user.client.id
    is_assigned_mover = current_user.mover and booking.mover_id == current_user.mover.id
    if not (is_client_owner or is_assigned_mover or current_user.role == "admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    from app.models.transaction import Transaction
    txs = db.query(Transaction).filter(Transaction.booking_id == booking.id).all()
    return {
        "transactions": [
            {
                "id": t.id,
                "booking_id": t.booking_id,
                "amount_cents": t.amount_cents,
                "currency": t.currency,
                "kind": t.kind,
                "status": t.status,
                "created_at": t.created_at.isoformat(),
            }
            for t in txs
        ]
    }