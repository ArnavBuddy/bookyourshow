"""Admin-only analytics API endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, status

from app.database import Database
from app.dependencies import get_db, require_admin
from app.repositories.analytics_repo import AnalyticsRepository
from app.schemas.analytics import AdminStatsResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/admin", tags=["Admin Analytics"])


def _get_analytics_service(db: Database = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(AnalyticsRepository(db))


@router.get("/stats", response_model=AdminStatsResponse, status_code=status.HTTP_200_OK)
def get_admin_stats(
    _admin: dict[str, Any] = Depends(require_admin),
    service: AnalyticsService = Depends(_get_analytics_service),
) -> AdminStatsResponse:
    """Return aggregated revenue, occupancy, category distribution, and recent bookings (Admin only)."""
    return service.get_dashboard_stats()
