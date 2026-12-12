"""SQLite repository for read-only admin analytics aggregations."""

from typing import Any

from app.database import Database


class AnalyticsRepository:
    """Executes aggregated SQL queries for admin dashboard visualizations."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def get_summary_counts(self, now_iso: str) -> dict[str, Any]:
        with self.db.get_connection() as conn:
            event_row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_events,
                    COALESCE(SUM(CASE WHEN date_time > ? THEN 1 ELSE 0 END), 0) AS upcoming_events,
                    COALESCE(SUM(CASE WHEN seats_available = 0 THEN 1 ELSE 0 END), 0) AS sold_out_events,
                    COALESCE(SUM(seats_available), 0) AS total_seats_available
                FROM events
                """,
                (now_iso,),
            ).fetchone()

            booking_row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN status = 'confirmed' THEN tickets ELSE 0 END), 0) AS total_tickets_sold,
                    COALESCE(SUM(CASE WHEN status = 'confirmed' THEN total_price ELSE 0.0 END), 0.0) AS total_revenue,
                    COALESCE(SUM(CASE WHEN status = 'confirmed' THEN 1 ELSE 0 END), 0) AS confirmed_bookings,
                    COALESCE(SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END), 0) AS cancelled_bookings
                FROM bookings
                """
            ).fetchone()

            return {
                "total_events": int(event_row["total_events"]),
                "upcoming_events": int(event_row["upcoming_events"]),
                "sold_out_events": int(event_row["sold_out_events"]),
                "total_seats_available": int(event_row["total_seats_available"]),
                "total_tickets_sold": int(booking_row["total_tickets_sold"]),
                "total_revenue": round(float(booking_row["total_revenue"]), 2),
                "confirmed_bookings": int(booking_row["confirmed_bookings"]),
                "cancelled_bookings": int(booking_row["cancelled_bookings"]),
            }

    def get_revenue_by_event(self) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    e.id AS event_id,
                    e.event_code,
                    e.name AS event_name,
                    e.category,
                    e.seats_available,
                    COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN b.tickets ELSE 0 END), 0) AS tickets_sold,
                    COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN b.total_price ELSE 0.0 END), 0.0) AS revenue
                FROM events e
                LEFT JOIN bookings b ON b.event_id = e.id
                GROUP BY e.id
                ORDER BY revenue DESC, tickets_sold DESC, e.date_time ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_category_breakdown(self) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    e.category,
                    COUNT(DISTINCT e.id) AS event_count,
                    COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN b.tickets ELSE 0 END), 0) AS tickets_sold,
                    COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN b.total_price ELSE 0.0 END), 0.0) AS revenue
                FROM events e
                LEFT JOIN bookings b ON b.event_id = e.id
                GROUP BY e.category
                ORDER BY event_count DESC, revenue DESC, e.category ASC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_recent_bookings(self, limit: int = 10) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    b.id,
                    u.name AS user_name,
                    u.email AS user_email,
                    e.name AS event_name,
                    e.event_code,
                    b.tickets,
                    b.total_price,
                    b.status,
                    b.booked_at
                FROM bookings b
                JOIN users u ON u.id = b.user_id
                JOIN events e ON e.id = b.event_id
                ORDER BY b.booked_at DESC, b.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
