"""Application configuration loaded from environment variables with safe defaults."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    """Centralized settings for database, authentication, and CORS."""

    def __init__(self) -> None:
        self.app_name: str = "Event Ticket Booking System API"
        self.database_path: str = os.getenv(
            "DATABASE_PATH",
            str(BASE_DIR / "event_booking.db"),
        )
        self.jwt_secret: str = os.getenv(
            "JWT_SECRET",
            "dev-secret-change-in-production-9f8e7d6c5b4a3210",
        )
        self.jwt_algorithm: str = "HS256"
        self.jwt_exp_minutes: int = int(os.getenv("JWT_EXP_MINUTES", "1440"))
        self.cors_origins: list[str] = [
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
            ).split(",")
            if origin.strip()
        ]


settings = Settings()
