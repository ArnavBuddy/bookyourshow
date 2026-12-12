"""HTTP security headers and sliding-window rate-limiting middleware."""

from collections import defaultdict, deque
import time

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Attaches defensive HTTP security headers and rate-limits sensitive endpoints."""

    def __init__(self, app) -> None:
        super().__init__(app)
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    @staticmethod
    def _is_rate_limited_path(method: str, path: str) -> bool:
        if method != "POST":
            return False
        return path == "/api/auth/login" or path.endswith("/book")

    async def dispatch(self, request: Request, call_next):
        if settings.rate_limit_enabled and self._is_rate_limited_path(
            request.method, request.url.path
        ):
            client_ip = request.client.host if request.client else "unknown"
            bucket_key = f"{client_ip}:{request.url.path}"
            now = time.monotonic()
            window = settings.rate_limit_window_seconds
            bucket = self._hits[bucket_key]

            while bucket and now - bucket[0] > window:
                bucket.popleft()

            if len(bucket) >= settings.rate_limit_max_requests:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too many requests. Please slow down and try again shortly."},
                )
            bucket.append(now)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        return response
