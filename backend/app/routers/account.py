"""Public account-deletion flow (Google Play requirement)."""
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password
from app.managers import user_manager
from app.models.push_token import PushToken


router = APIRouter(prefix="/account", tags=["account"])


_FORM_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Delete your MaatMovers account</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{{font-family:system-ui,sans-serif;max-width:560px;margin:2rem auto;padding:0 1rem;color:#101b17;background:#f6f3ec}}
h1{{color:#1d4b3b}}input,button{{font-size:1rem;padding:.6rem;width:100%;box-sizing:border-box;margin:.4rem 0;border-radius:6px;border:1px solid #dce3df}}
button{{background:#aa3333;color:#fff;border:none;font-weight:700;cursor:pointer}}
.err{{color:#aa3333}}.meta{{color:#69756f;font-size:.9rem}}
</style></head><body>
<h1>Delete your MaatMovers account</h1>
<p>Enter the email address on your account. We will deactivate it and remove
your device push tokens. Booking and payment records are retained for audit.</p>
{msg}
<form method="post" action="/account/delete">
  <input type="email" name="email" placeholder="you@example.com" required>
  <input type="password" name="password" placeholder="Your password" required>
  <button type="submit">Delete my account</button>
</form>
<p class="meta">If you have active bookings, finish or cancel them first.
Questions: <a href="mailto:support@maatmovers.com">support@maatmovers.com</a></p>
</body></html>"""


@router.get("/delete", response_class=HTMLResponse)
def delete_page() -> str:
    """Public HTML form for account deletion."""
    return _FORM_HTML.format(msg="")


@router.post("/delete", response_class=HTMLResponse)
def delete_account(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Verify credentials and soft-delete the account."""
    user = user_manager.authenticate(db, email, password)
    if user is None:
        return _FORM_HTML.format(
            msg='<p class="err">Invalid email or password.</p>'
        )

    # Same guards as DELETE /users/me
    active = []
    if user.client:
        from app.managers import booking_manager
        active += [
            b for b in booking_manager.list_for_client(db, user.client.id)
            if b.status in ("pending", "accepted", "in_progress")
        ]
    if user.mover:
        from app.managers import booking_manager
        active += [
            b for b in booking_manager.list_for_mover(db, user.mover.id)
            if b.status in ("pending", "accepted", "in_progress")
        ]

    if active:
        return _FORM_HTML.format(
            msg=(
                f'<p class="err">You have {len(active)} active booking(s). '
                "Finish or cancel them before deleting your account.</p>"
            )
        )

    db.query(PushToken).filter(PushToken.user_id == user.id).delete()
    user.is_active = False
    user.updated_at = datetime.now(timezone.utc)
    db.commit()

    print(f"[account] web deletion for user={user.id} email={user.email}")
    return (
        "<!doctype html><html><body style='font-family:system-ui;padding:2rem;"
        "background:#f6f3ec;color:#101b17'>"
        "<h1 style='color:#1d4b3b'>Account deleted</h1>"
        "<p>Your MaatMovers account has been deactivated.</p>"
        "</body></html>"
    )