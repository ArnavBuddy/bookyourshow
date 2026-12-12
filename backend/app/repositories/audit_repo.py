"""SQLite repository for admin audit trail logging."""

from datetime import datetime, timezone
from typing import Any

from app.database import Database


class AuditLogRepository:
    """Records and retrieves timestamped administrative actions."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def record(
        self,
        *,
        actor: dict[str, Any],
        action: str,
        target_type: str,
        target_id: int,
        details: str,
    ) -> None:
        now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with self.db.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (
                    actor_id, actor_name, actor_email, action, target_type, target_id, details, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    actor["id"],
                    actor["name"],
                    actor["email"],
                    action,
                    target_type,
                    target_id,
                    details,
                    now_iso,
                ),
            )

    def list_recent(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, actor_id, actor_name, actor_email, action, target_type, target_id, details, created_at
                FROM audit_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
