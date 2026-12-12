"""Admin analytics response schemas for dashboard charts and KPIs."""

from typing import Literal

from pydantic import BaseModel


class AdminSummaryStats(BaseModel):
    """High-level KPI summary across all events and bookings."""

    total_events: int
    upcoming_events: int
    sold_out_events: int
    total_seats_available: int
    total_tickets_sold: int
    total_revenue: float
    confirmed_bookings: int
    cancelled_bookings: int


class EventRevenueStat(BaseModel):
    """Revenue and seat occupancy metrics for a single event."""

    event_id: int
    event_code: str
    event_name: str
    category: str
    tickets_sold: int
    seats_available: int
    total_capacity: int
    occupancy_pct: float
    revenue: float


class CategoryStat(BaseModel):
    """Aggregated event count, tickets sold, and revenue per category."""

    category: str
    event_count: int
    tickets_sold: int
    revenue: float


class RecentBookingStat(BaseModel):
    """Recent booking feed item for admin monitoring."""

    id: int
    user_name: str
    user_email: str
    event_name: str
    event_code: str
    tickets: int
    total_price: float
    status: Literal["confirmed", "cancelled"]
    booked_at: str


class AdminStatsResponse(BaseModel):
    """Complete payload returned by GET /api/admin/stats."""

    summary: AdminSummaryStats
    revenue_by_event: list[EventRevenueStat]
    category_breakdown: list[CategoryStat]
    recent_bookings: list[RecentBookingStat]
