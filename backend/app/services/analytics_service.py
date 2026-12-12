"""Business logic for computing admin analytics and occupancy metrics."""

from datetime import datetime, timezone

from app.repositories.analytics_repo import AnalyticsRepository
from app.schemas.analytics import (
    AdminStatsResponse,
    AdminSummaryStats,
    CategoryStat,
    EventRevenueStat,
    RecentBookingStat,
)


class AnalyticsService:
    """Computes normalized dashboard KPIs, occupancy ratios, and chart datasets."""

    def __init__(self, analytics_repo: AnalyticsRepository) -> None:
        self.analytics_repo = analytics_repo

    @staticmethod
    def _utc_now_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    @staticmethod
    def _compute_occupancy(tickets_sold: int, seats_available: int) -> tuple[int, float]:
        total_capacity = tickets_sold + seats_available
        if total_capacity <= 0:
            return 0, 0.0
        return total_capacity, round((tickets_sold / total_capacity) * 100.0, 1)

    def get_dashboard_stats(self) -> AdminStatsResponse:
        now_iso = self._utc_now_iso()
        summary = AdminSummaryStats(**self.analytics_repo.get_summary_counts(now_iso))

        revenue_by_event: list[EventRevenueStat] = []
        for row in self.analytics_repo.get_revenue_by_event():
            tickets_sold = int(row["tickets_sold"])
            seats_available = int(row["seats_available"])
            total_capacity, occupancy_pct = self._compute_occupancy(tickets_sold, seats_available)
            revenue_by_event.append(
                EventRevenueStat(
                    event_id=int(row["event_id"]),
                    event_code=row["event_code"],
                    event_name=row["event_name"],
                    category=row["category"],
                    tickets_sold=tickets_sold,
                    seats_available=seats_available,
                    total_capacity=total_capacity,
                    occupancy_pct=occupancy_pct,
                    revenue=round(float(row["revenue"]), 2),
                )
            )

        category_breakdown = [
            CategoryStat(
                category=row["category"],
                event_count=int(row["event_count"]),
                tickets_sold=int(row["tickets_sold"]),
                revenue=round(float(row["revenue"]), 2),
            )
            for row in self.analytics_repo.get_category_breakdown()
        ]

        recent_bookings = [
            RecentBookingStat(**row)
            for row in self.analytics_repo.get_recent_bookings(limit=10)
        ]

        return AdminStatsResponse(
            summary=summary,
            revenue_by_event=revenue_by_event,
            category_breakdown=category_breakdown,
            recent_bookings=recent_bookings,
        )
