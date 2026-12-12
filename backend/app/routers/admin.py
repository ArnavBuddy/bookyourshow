"""Admin-only analytics, audit log, and CSV export API endpoints."""

import csv
import io
from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status

from app.database import Database
from app.dependencies import get_db, require_admin
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.audit_repo import AuditLogRepository
from app.schemas.analytics import AdminStatsResponse, AuditLogResponse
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


@router.get("/audit-logs", response_model=list[AuditLogResponse], status_code=status.HTTP_200_OK)
def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    _admin: dict[str, Any] = Depends(require_admin),
    db: Database = Depends(get_db),
) -> list[AuditLogResponse]:
    """Return recent timestamped administrative actions (Admin only)."""
    rows = AuditLogRepository(db).list_recent(limit=limit)
    return [AuditLogResponse(**row) for row in rows]


@router.get("/export/bookings.csv", status_code=status.HTTP_200_OK)
def export_bookings_csv(
    _admin: dict[str, Any] = Depends(require_admin),
    db: Database = Depends(get_db),
) -> Response:
    """Export the full bookings roster as a downloadable CSV file (Admin only)."""
    rows = AnalyticsRepository(db).get_recent_bookings(limit=5000)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "booking_id",
            "user_name",
            "user_email",
            "event_code",
            "event_name",
            "tickets",
            "total_price",
            "status",
            "booked_at",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row["id"],
                row["user_name"],
                row["user_email"],
                row["event_code"],
                row["event_name"],
                row["tickets"],
                float(row["total_price"]),
                row["status"],
                row["booked_at"],
            ]
        )

    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="bookyourshow-bookings.csv"'},
    )
