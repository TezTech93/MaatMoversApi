"""Response serializers. Routers return plain dicts; these functions produce them."""
import json

from app.models.booking import Booking
from app.models.client import Client
from app.models.escalation import Escalation
from app.models.mover import Mover
from app.models.notification import Notification
from app.models.service import Service
from app.models.user import User
from app.models.shift_post import ShiftPost
from app.models.feed_post import FeedPost
from app.models.worker_application import WorkerApplication


def _iso(dt):
    return dt.isoformat() if dt else None


def _parse_permissions(raw: str) -> list:
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return data if isinstance(data, list) else []
    except (ValueError, TypeError):
        return []


def serialize_user(user: User) -> dict:
    """Public shape of a user, matching the Phase 1 contract."""
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "role": user.role,
        "permissions": _parse_permissions(user.permissions),
        "phone": user.phone,
        "is_active": user.is_active,
        "strikes": user.strikes,
        "is_blocked": user.is_blocked,
        "created_at": _iso(user.created_at),
        "updated_at": _iso(user.updated_at),
        "mover_profile": serialize_mover(user.mover) if user.mover else None,
        "client_profile": serialize_client(user.client) if user.client else None,
    }


def serialize_mover(m: Mover) -> dict:
    skills = []
    if m.skills:
        try:
            parsed = json.loads(m.skills)
            if isinstance(parsed, list):
                skills = parsed
        except (ValueError, TypeError):
            skills = []
    return {
        "id": m.id,
        "user_id": m.user_id,
        "service_radius_miles": m.service_radius_miles,
        "home_address": m.home_address,
        "home_lat": m.home_lat,
        "home_lng": m.home_lng,
        "bio": m.bio,
        "skills": skills,
        "verification_status": m.verification_status,
        "stripe_connect_id": m.stripe_connect_id,
        "stripe_connect_charges_enabled": m.stripe_connect_charges_enabled,
        "stripe_connect_payouts_enabled": m.stripe_connect_payouts_enabled,
        "stripe_connect_details_submitted": m.stripe_connect_details_submitted,
        "stripe_connect_onboarded_at": _iso(m.stripe_connect_onboarded_at),
        "created_at": _iso(m.created_at),
    }


def serialize_client(c: Client) -> dict:
    return {
        "id": c.id,
        "user_id": c.user_id,
        "default_address": c.default_address,
        "default_lat": c.default_lat,
        "default_lng": c.default_lng,
        "stripe_customer_id": c.stripe_customer_id,
        "created_at": _iso(c.created_at),
    }


def serialize_service(s: Service) -> dict:
    return {
        "id": s.id,
        "name": s.name,
        "description": s.description,
        "base_price_cents": s.base_price_cents,
        "per_mile_cents": s.per_mile_cents,
        "estimated_duration_minutes": s.estimated_duration_minutes,
        "is_active": s.is_active,
    }


def serialize_booking(b: Booking) -> dict:
    return {
        "id": b.id,
        "client_id": b.client_id,
        "mover_id": b.mover_id,
        "service_id": b.service_id,
        "status": b.status,
        "pickup_address": b.pickup_address,
        "pickup_lat": b.pickup_lat,
        "pickup_lng": b.pickup_lng,
        "dropoff_address": b.dropoff_address,
        "dropoff_lat": b.dropoff_lat,
        "dropoff_lng": b.dropoff_lng,
        "scheduled_at": _iso(b.scheduled_at),
        "distance_miles": b.distance_miles,
        "total_cents": b.total_cents,
        "deposit_cents": b.deposit_cents,
        "cancelled_at": _iso(b.cancelled_at),
        "cancellation_reason": b.cancellation_reason,
        "created_at": _iso(b.created_at),
        "updated_at": _iso(b.updated_at),
        "labor_type": b.labor_type,
        "crew_size": b.crew_size,
        "hours": b.hours,
        "site_instructions": b.site_instructions,
        "equipment_needed": b.equipment_needed,
        "guest_email": b.guest_email,
        "guest_phone": b.guest_phone,
        "confirmation_token": b.confirmation_token,
        "service": serialize_service(b.service) if b.service else None,
    }

def serialize_shift_post(p: "ShiftPost", poster_username: str | None = None,
                         claimant_username: str | None = None) -> dict:
    return {
        "id": p.id,
        "poster_user_id": p.poster_user_id,
        "poster_username": poster_username,
        "kind": p.kind,
        "labor_type": p.labor_type,
        "scheduled_at": _iso(p.scheduled_at),
        "hours": p.hours,
        "location": p.location,
        "booking_id": p.booking_id,
        "description": p.description,
        "status": p.status,
        "claimed_by_user_id": p.claimed_by_user_id,
        "claimed_by_username": claimant_username,
        "claimed_at": _iso(p.claimed_at),
        "approved_at": _iso(p.approved_at),
        "approved_by_id": p.approved_by_id,
        "created_at": _iso(p.created_at),
    }


def serialize_feed_post(p: "FeedPost", author_username: str | None = None) -> dict:
    return {
        "id": p.id,
        "author_user_id": p.author_user_id,
        "author_username": author_username,
        "body": p.body,
        "tag": p.tag,
        "is_hidden": p.is_hidden,
        "created_at": _iso(p.created_at),
    }

def serialize_notification(n: Notification) -> dict:
    data = None
    if n.data_json:
        try:
            data = json.loads(n.data_json)
        except (ValueError, TypeError):
            data = None
    return {
        "id": n.id,
        "kind": n.kind,
        "title": n.title,
        "body": n.body,
        "data": data,
        "read": n.is_read,
        "created_at": _iso(n.created_at),
    }


def serialize_manager(user: User) -> dict:
    """Manager view for the admin panel. Distinct from the self view."""
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "role": user.role,
        "permissions": _parse_permissions(user.permissions),
        "phone": user.phone,
        "is_active": user.is_active,
        "created_at": _iso(user.created_at),
        "updated_at": _iso(user.updated_at),
    }


def serialize_escalation(e: Escalation) -> dict:
    return {
        "id": e.id,
        "created_by_id": e.created_by_id,
        "subject": e.subject,
        "body": e.body,
        "related_user_id": e.related_user_id,
        "related_booking_id": e.related_booking_id,
        "status": e.status,
        "resolved_by_id": e.resolved_by_id,
        "resolved_at": _iso(e.resolved_at),
        "created_at": _iso(e.created_at),
    }

def serialize_strike(strike, creator_username=None) -> dict:
    return {
        "id": strike.id,
        "user_id": strike.user_id,
        "booking_id": strike.booking_id,
        "reason": strike.reason,
        "issued_at": _iso(strike.issued_at),
        "created_by_id": strike.created_by_id,
        "created_by_username": creator_username,
    }

def serialize_worker_application(
    app: "WorkerApplication",
    applicant_username: str | None = None,
    applicant_email: str | None = None,
    reviewer_username: str | None = None,
) -> dict:
    answers = {}
    if app.answers_json:
        try:
            parsed = json.loads(app.answers_json)
            if isinstance(parsed, dict):
                answers = parsed
        except (ValueError, TypeError):
            answers = {}
    return {
        "id": app.id,
        "mover_id": app.mover_id,
        "user_id": app.user_id,
        "applicant_username": applicant_username,
        "applicant_email": applicant_email,
        "status": app.status,
        "answers": answers,
        "resume_filename": app.resume_filename,
        "resume_content_type": app.resume_content_type,
        "resume_size_bytes": app.resume_size_bytes,
        "has_resume": bool(app.resume_path),
        "submitted_at": _iso(app.submitted_at),
        "reviewed_at": _iso(app.reviewed_at),
        "reviewed_by_username": reviewer_username,
        "rejection_reason": app.rejection_reason,
    }