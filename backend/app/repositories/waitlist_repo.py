"""SQLite repository for sold-out event waitlists and user notifications."""

from datetime import datetime, timezone
from typing import Any

from app.database import Database


class WaitlistRepository:
    """Manages waitlist enrollment, FIFO queue positions, and seat-availability notifications."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def find_active_entry(self, user_id: int, event_id: int) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM waitlist_entries
                WHERE user_id = ? AND event_id = ? AND status = 'waiting'
                LIMIT 1
                """,
                (user_id, event_id),
            ).fetchone()
            return dict(row) if row else None

    def join(self, user_id: int, event_id: int) -> dict[str, Any]:
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO waitlist_entries (user_id, event_id, status, created_at)
                VALUES (?, ?, 'waiting', ?)
                """,
                (user_id, event_id, now_iso),
            )
            entry_id = int(cursor.lastrowid)
            row = conn.execute(
                """
                SELECT
                    w.id, w.event_id, w.status, w.created_at, w.notified_at,
                    e.event_code, e.name AS event_name, e.venue AS event_venue,
                    e.date_time AS event_date_time, e.seats_available,
                    (
                        SELECT COUNT(*)
                        FROM waitlist_entries w2
                        WHERE w2.event_id = w.event_id AND w2.status = 'waiting' AND w2.id <= w.id
                    ) AS position
                FROM waitlist_entries w
                JOIN events e ON e.id = w.event_id
                WHERE w.id = ?
                """,
                (entry_id,),
            ).fetchone()
            return dict(row)

    def leave(self, user_id: int, event_id: int) -> bool:
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                """
                DELETE FROM waitlist_entries
                WHERE user_id = ? AND event_id = ? AND status = 'waiting'
                """,
                (user_id, event_id),
            )
            return cursor.rowcount > 0

    def list_by_user(self, user_id: int) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    w.id, w.event_id, w.status, w.created_at, w.notified_at,
                    e.event_code, e.name AS event_name, e.venue AS event_venue,
                    e.date_time AS event_date_time, e.seats_available,
                    CASE
                        WHEN w.status = 'waiting' THEN (
                            SELECT COUNT(*)
                            FROM waitlist_entries w2
                            WHERE w2.event_id = w.event_id AND w2.status = 'waiting' AND w2.id <= w.id
                        )
                        ELSE NULL
                    END AS position
                FROM waitlist_entries w
                JOIN events e ON e.id = w.event_id
                WHERE w.user_id = ?
                ORDER BY w.created_at DESC, w.id DESC
                """,
                (user_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def notify_waiting_for_event(
        self,
        *,
        event_id: int,
        event_name: str,
        seats_available: int,
        reason: str = "cancellation",
    ) -> list[int]:
        """Mark waiting users for an event as notified and create unread in-app notifications."""
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        source_text = "a cancellation" if reason == "cancellation" else "new seats being released"
        message = (
            f"Tickets are now available for {event_name} ({seats_available} seat"
            f"{'s' if seats_available != 1 else ''} open due to {source_text}). Book now before they sell out!"
        )
        with self.db.get_connection() as conn:
            waiting_rows = conn.execute(
                """
                SELECT id, user_id FROM waitlist_entries
                WHERE event_id = ? AND status = 'waiting'
                ORDER BY id ASC
                """,
                (event_id,),
            ).fetchall()
            if not waiting_rows:
                return []

            notified_user_ids: list[int] = []
            for row in waiting_rows:
                conn.execute(
                    """
                    UPDATE waitlist_entries
                    SET status = 'notified', notified_at = ?
                    WHERE id = ?
                    """,
                    (now_iso, row["id"]),
                )
                conn.execute(
                    """
                    INSERT INTO notifications (user_id, event_id, message, is_read, created_at)
                    VALUES (?, ?, ?, 0, ?)
                    """,
                    (row["user_id"], event_id, message, now_iso),
                )
                notified_user_ids.append(int(row["user_id"]))
            return notified_user_ids

    def list_notifications(self, user_id: int, limit: int = 30) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    n.id, n.event_id, e.event_code, e.name AS event_name,
                    n.message, n.is_read, n.created_at
                FROM notifications n
                JOIN events e ON e.id = n.event_id
                WHERE n.user_id = ?
                ORDER BY n.is_read ASC, n.id DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [{**dict(r), "is_read": bool(r["is_read"])} for r in rows]

    def mark_notification_read(self, notification_id: int, user_id: int) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE notifications
                SET is_read = 1
                WHERE id = ? AND user_id = ?
                """,
                (notification_id, user_id),
            )
            if cursor.rowcount == 0:
                return None
            row = conn.execute(
                """
                SELECT
                    n.id, n.event_id, e.event_code, e.name AS event_name,
                    n.message, n.is_read, n.created_at
                FROM notifications n
                JOIN events e ON e.id = n.event_id
                WHERE n.id = ?
                """,
                (notification_id,),
            ).fetchone()
            return {**dict(row), "is_read": bool(row["is_read"])} if row else None
