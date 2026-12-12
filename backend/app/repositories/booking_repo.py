"""SQLite repository for atomic ticket bookings, seat additions, and cancellations."""

from datetime import datetime, timezone
from typing import Any

from app.database import Database


BOOKING_JOIN_SELECT = """
SELECT
    b.id,
    b.user_id,
    b.event_id,
    e.event_code,
    e.name AS event_name,
    e.venue AS event_venue,
    e.category AS event_category,
    e.date_time AS event_date_time,
    b.tickets,
    b.unit_price,
    b.total_price,
    b.booked_at,
    b.status
FROM bookings b
JOIN events e ON e.id = b.event_id
"""


class BookingRepository:
    """Encapsulates transactional SQL operations for bookings and seat inventory."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def find_by_id(self, booking_id: int) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            row = conn.execute(
                f"{BOOKING_JOIN_SELECT} WHERE b.id = ?",
                (booking_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_by_user(self, user_id: int) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                f"{BOOKING_JOIN_SELECT} WHERE b.user_id = ? ORDER BY b.booked_at DESC, b.id DESC",
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def create_booking_atomic(
        self,
        *,
        user_id: int,
        event_id: int,
        tickets: int,
        unit_price: float,
        booked_at: str,
    ) -> dict[str, Any] | None:
        """Atomically deduct seats and insert a confirmed booking in one SQLite transaction."""
        total_price = round(unit_price * tickets, 2)
        with self.db.get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            updated = conn.execute(
                """
                UPDATE events
                SET seats_available = seats_available - ?, updated_at = ?
                WHERE id = ? AND seats_available >= ?
                """,
                (tickets, booked_at, event_id, tickets),
            )
            if updated.rowcount == 0:
                return None

            cursor = conn.execute(
                """
                INSERT INTO bookings (
                    user_id, event_id, tickets, unit_price, total_price, booked_at, status
                )
                VALUES (?, ?, ?, ?, ?, ?, 'confirmed')
                """,
                (user_id, event_id, tickets, unit_price, total_price, booked_at),
            )
            booking_id = cursor.lastrowid
            row = conn.execute(
                f"{BOOKING_JOIN_SELECT} WHERE b.id = ?",
                (booking_id,),
            ).fetchone()
            return dict(row)

    def add_seats_atomic(self, event_id: int, seats: int) -> dict[str, Any] | None:
        """Atomically increment seats_available for an event."""
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with self.db.get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            updated = conn.execute(
                """
                UPDATE events
                SET seats_available = seats_available + ?, updated_at = ?
                WHERE id = ?
                """,
                (seats, now_iso, event_id),
            )
            if updated.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            return dict(row)

    def cancel_booking_atomic(self, booking_id: int) -> dict[str, Any] | None:
        """Atomically mark a confirmed booking as cancelled and return its tickets to the event."""
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with self.db.get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            booking_row = conn.execute(
                "SELECT id, event_id, tickets, status FROM bookings WHERE id = ?",
                (booking_id,),
            ).fetchone()
            if booking_row is None or booking_row["status"] != "confirmed":
                return None

            conn.execute(
                "UPDATE bookings SET status = 'cancelled' WHERE id = ? AND status = 'confirmed'",
                (booking_id,),
            )
            conn.execute(
                """
                UPDATE events
                SET seats_available = seats_available + ?, updated_at = ?
                WHERE id = ?
                """,
                (booking_row["tickets"], now_iso, booking_row["event_id"]),
            )
            row = conn.execute(
                f"{BOOKING_JOIN_SELECT} WHERE b.id = ?",
                (booking_id,),
            ).fetchone()
            return dict(row)
