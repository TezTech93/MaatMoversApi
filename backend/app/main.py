"""FastAPI application entrypoint for MaatLabor."""
import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import (
    about,
    account,
    admin,
    auth,
    bookings,
    clients,
    feed,
    movers,
    notifications,
    payments,
    services,
    shifts,
    users,
    worker_applications,
)


logger = logging.getLogger("maatlabor")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


def create_app() -> FastAPI:
    app = FastAPI(title=settings.APP_NAME)

    origins = settings.cors_origins()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins if origins else ["*"],
        allow_credentials=bool(origins) and "*" not in origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        logger.info("req rid=%s method=%s path=%s", rid, request.method, request.url.path)
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response

    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(clients.router)
    app.include_router(movers.router)
    app.include_router(services.router)
    app.include_router(bookings.router)
    app.include_router(payments.router)
    app.include_router(notifications.router)
    app.include_router(about.router)
    app.include_router(account.router)
    app.include_router(admin.router)
    app.include_router(shifts.router)
    app.include_router(feed.router)
    app.include_router(worker_applications.router)

    @app.get("/healthz", tags=["meta"])
    def healthz() -> dict:
        return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}

    return app


app = create_app()