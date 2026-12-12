"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Database
from app.middleware import SecurityAndRateLimitMiddleware
from app.routers import admin as admin_router
from app.routers import auth as auth_router
from app.routers import bookings as bookings_router
from app.routers import chat as chat_router
from app.routers import events as events_router
from app.routers import waitlist as waitlist_router


def create_app(db_path: str | None = None) -> FastAPI:
    """Create and configure a FastAPI application instance backed by SQLite."""
    app = FastAPI(
        title=settings.app_name,
        version="1.3.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        description="RESTful API for Event Ticket Booking System with JWT auth, RBAC, real-time SSE, waitlist auto-notifications, AI chatbot, analytics, and audit logs.",
    )

    app.add_middleware(SecurityAndRateLimitMiddleware)
    import os

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=os.getenv("CORS_ORIGIN_REGEX") or r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    database = Database(db_path or settings.database_path)
    database.initialize()
    app.state.db = database

    app.include_router(auth_router.router)
    app.include_router(events_router.router)
    app.include_router(bookings_router.router)
    app.include_router(waitlist_router.router)
    app.include_router(chat_router.router)
    app.include_router(admin_router.router)

    @app.get("/api/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
