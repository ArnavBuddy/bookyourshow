"""SQLite repository for user persistence."""

from datetime import datetime, timezone
from typing import Any

from app.database import Database


class UserRepository:
    """Encapsulates SQL queries for the users table."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def find_by_email(self, email: str) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            row = conn.execute(
                "SELECT id, name, email, password_hash, role, created_at FROM users WHERE LOWER(email) = LOWER(?)",
                (email,),
            ).fetchone()
            return dict(row) if row else None

    def find_by_id(self, user_id: int) -> dict[str, Any] | None:
        with self.db.get_connection() as conn:
            row = conn.execute(
                "SELECT id, name, email, role, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def create(self, name: str, email: str, password_hash: str, role: str = "user") -> dict[str, Any]:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.db.get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (name, email, password_hash, role, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, email.lower(), password_hash, role, now_iso),
            )
            user_id = cursor.lastrowid
            row = conn.execute(
                "SELECT id, name, email, role, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row)
