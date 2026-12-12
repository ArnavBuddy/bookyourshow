"""Application configuration loaded from .env files and environment variables with safe defaults."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_GEMINI_MODELS = "gemini-2.5-flash,gemini-2.5-flash-lite,gemini-2.0-flash"


def load_dotenv_file(env_path: Path) -> dict[str, str]:
    """Parse a .env file into a dictionary without requiring external dependencies."""
    loaded: dict[str, str] = {}
    if not env_path.is_file():
        return loaded
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            loaded[key] = value
    return loaded


def _bootstrap_dotenv() -> None:
    """Load backend/.env (and repo-root .env as fallback) into os.environ if not already set."""
    for candidate in (BASE_DIR / ".env", BASE_DIR.parent / ".env"):
        for key, value in load_dotenv_file(candidate).items():
            if value and not os.environ.get(key):
                os.environ[key] = value


_bootstrap_dotenv()


class Settings:
    """Centralized settings for database, authentication, RBAC, rate limiting, Gemini AI, and CORS."""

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
        # Optional secret required to register admin accounts via API; disabled when unset.
        self.admin_invite_secret: str | None = os.getenv("ADMIN_INVITE_SECRET") or None
        # Free-tier Google Gemini API Key (https://aistudio.google.com/apikey) & auto-failover model list
        self.gemini_api_key: str | None = os.getenv("GEMINI_API_KEY") or None
        raw_models = os.getenv("GEMINI_MODELS", DEFAULT_GEMINI_MODELS)
        models = [m.strip() for m in raw_models.split(",") if m.strip()]
        single_model = (os.getenv("GEMINI_MODEL") or "").strip()
        if single_model and single_model not in models:
            models.insert(0, single_model)
        self.gemini_models: list[str] = models or DEFAULT_GEMINI_MODELS.split(",")
        self.gemini_model: str = self.gemini_models[0]
        # Sliding-window rate limiting for login and booking endpoints
        self.rate_limit_enabled: bool = (
            os.getenv("RATE_LIMIT_ENABLED", "true").strip().lower() == "true"
        )
        self.rate_limit_window_seconds: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
        self.rate_limit_max_requests: int = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "60"))
        self.cors_origins: list[str] = [
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
            ).split(",")
            if origin.strip()
        ]


settings = Settings()
