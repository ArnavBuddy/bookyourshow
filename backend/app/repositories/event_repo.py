"""SQLite repository for event persistence and search queries."""

from datetime import datetime, timezone
from typing import Any

from app.database import Database


class EventRepository:
    """Encapsulates all SQL queries for the events table."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def find_by_id(self, event_id: int) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            return dict(row) if row else None

    def find_by_code(self, event_code: str) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM events WHERE LOWER(event_code) = LOWER(?)",
                (event_code,),
            ).fetchone()
            return dict(row) if row else None

    def list_upcoming(self, now_iso: str) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE date_time > ? ORDER BY date_time ASC",
                (now_iso,),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_all(self) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute("SELECT * FROM events ORDER BY date_time ASC").fetchall()
            return [dict(r) for r in rows]

    def search(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        include_past: bool = False,
        now_iso: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []

        if not include_past and now_iso is not None:
            clauses.append("date_time > ?")
            params.append(now_iso)
        if name:
            clauses.append("LOWER(name) LIKE ?")
            params.append(f"%{name.strip().lower()}%")
        if venue:
            clauses.append("LOWER(venue) LIKE ?")
            params.append(f"%{venue.strip().lower()}%")
        if category:
            clauses.append("LOWER(category) = ?")
            params.append(category.strip().lower())
        if start_date:
            clauses.append("date_time >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("date_time <= ?")
            params.append(end_date)
        if min_price is not None:
            clauses.append("ticket_price >= ?")
            params.append(min_price)
        if max_price is not None:
            clauses.append("ticket_price <= ?")
            params.append(max_price)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM events {where_sql} ORDER BY date_time ASC"

        with self.db.get_connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO events (
                    event_code, name, venue, category, date_time,
                    ticket_price, seats_available, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["event_code"],
                    data["name"],
                    data["venue"],
                    data["category"],
                    data["date_time"],
                    data["ticket_price"],
                    data["seats_available"],
                    now_iso,
                    now_iso,
                ),
            )
            event_id = cursor.lastrowid
            row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            return dict(row)

    def update(self, event_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
        if not fields:
            return self.find_by_id(event_id)

        fields = {**fields, "updated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat()}
        assignments = ", ".join(f"{col} = ?" for col in fields)
        params = list(fields.values()) + [event_id]

        with self.db.get_connection() as conn:
            conn.execute(f"UPDATE events SET {assignments} WHERE id = ?", params)
            row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            return dict(row) if row else None

    def delete(self, event_id: int) -> bool:
        with self.db.get_connection() as conn:
            cursor = conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
            return cursor.rowcount > 0
