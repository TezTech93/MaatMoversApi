"""Public app metadata + privacy policy (JSON or HTML)."""
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse


router = APIRouter(prefix="/about", tags=["about"])


def _privacy_data() -> dict:
    return {
        "version": "1.1",
        "last_updated": "2026-11-21",
        "contact_email": "support@maatmovers.com",
        "summary": (
            "MaatLabor collects only what it needs to run an on-demand workforce "
            "marketplace: account details, job coordinates, worker skills, and "
            "payment data handled by Stripe. We do not sell your data."
        ),
        "sections": [
            {"heading": "Information we collect", "body": "..."},
            {"heading": "How we use your information", "body": "..."},
            {"heading": "Third-party services", "body": "..."},
            {"heading": "Data retention", "body": "..."},
            {"heading": "Your rights", "body": "..."},
            {"heading": "Deleting your account", "body": "..."},
            {"heading": "Contact", "body": "..."},
        ],
    }


@router.get("")
def about() -> dict:
    return {
        "name": "MaatMovers",
        "version": "0.7.1",
        "description": "On-demand workforce marketplace — book workers for moving, loading, and more",
        "support_email": "support@maatmovers.com",
        "privacy_url": "https://maatmovers-api.onrender.com/about/privacy",
        "delete_account_url": "https://maatmovers-api.onrender.com/account/delete",
    }


@router.get("/privacy")
def privacy(request: Request):
    """Privacy policy. Returns HTML for browsers, JSON for API clients."""
    data = _privacy_data()
    accept = request.headers.get("accept", "")
    if "text/html" in accept:
        sections_html = "".join(
            f"<h2>{s['heading']}</h2><p>{s['body']}</p>"
            for s in data["sections"]
        )
        html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>MaatMovers Privacy Policy</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem;color:#101b17;background:#f6f3ec}}
h1{{color:#1d4b3b}}h2{{color:#1d4b3b;margin-top:2rem}}
a{{color:#1d4b3b}}.meta{{color:#69756f;font-size:.9rem}}
</style></head><body>
<h1>MaatMovers Privacy Policy</h1>
<p class="meta">Version {data['version']} · Last updated {data['last_updated']}</p>
<p>{data['summary']}</p>
{sections_html}
<p><strong>Contact:</strong> <a href="mailto:{data['contact_email']}">{data['contact_email']}</a></p>
</body></html>"""
        return HTMLResponse(content=html)
    return data