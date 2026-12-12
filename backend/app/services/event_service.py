"""Event business logic and validation."""

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status

from app.repositories.event_repo import EventRepository
from app.schemas.event import EventCreate, EventResponse, EventUpdate, normalize_utc_iso


class EventService:
    """Enforces event domain rules including unique event codes and search filtering."""

    def __init__(self, event_repo: EventRepository) -> None:
        self.event_repo = event_repo

    @staticmethod
    def _utc_now_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    def _ensure_unique_code(self, event_code: str, exclude_event_id: int | None = None) -> None:
        existing = self.event_repo.find_by_code(event_code)
        if existing is not None and existing["id"] != exclude_event_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"An event with event code '{event_code}' already exists.",
            )

    def create_event(self, payload: EventCreate) -> EventResponse:
        self._ensure_unique_code(payload.event_code)
        created = self.event_repo.create(payload.model_dump())
        return EventResponse(**created)

    def list_upcoming_events(self, include_past: bool = False) -> list[EventResponse]:
        if include_past:
            rows = self.event_repo.list_all()
        else:
            rows = self.event_repo.list_upcoming(self._utc_now_iso())
        return [EventResponse(**row) for row in rows]

    def search_events(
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
    ) -> list[EventResponse]:
        normalized_start = self._parse_optional_date(start_date, "start_date")
        normalized_end = self._parse_optional_date(end_date, "end_date")

        if min_price is not None and max_price is not None and min_price > max_price:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="min_price cannot be greater than max_price.",
            )

        rows = self.event_repo.search(
            name=name,
            venue=venue,
            category=category,
            start_date=normalized_start,
            end_date=normalized_end,
            min_price=min_price,
            max_price=max_price,
            include_past=include_past,
            now_iso=self._utc_now_iso(),
        )
        return [EventResponse(**row) for row in rows]

    @staticmethod
    def _parse_optional_date(raw: str | None, field_name: str) -> str | None:
        if not raw:
            return None
        try:
            # Support plain YYYY-MM-DD dates by expanding end_date to end of day
            cleaned = raw.strip()
            if len(cleaned) == 10:
                cleaned = (
                    f"{cleaned}T23:59:59+00:00"
                    if field_name == "end_date"
                    else f"{cleaned}T00:00:00+00:00"
                )
            return normalize_utc_iso(cleaned)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid {field_name} format. Use ISO 8601 (e.g., 2026-12-20 or 2026-12-20T18:00:00Z).",
            ) from exc

    def update_event(self, event_id: int, payload: EventUpdate) -> EventResponse:
        existing = self.event_repo.find_by_id(event_id)
        if existing is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with ID {event_id} not found.",
            )

        updates: dict[str, Any] = payload.model_dump(exclude_unset=True)
        if "event_code" in updates and updates["event_code"] is not None:
            self._ensure_unique_code(updates["event_code"], exclude_event_id=event_id)

        updated = self.event_repo.update(event_id, updates)
        return EventResponse(**updated)

    def delete_event(self, event_id: int) -> dict[str, str]:
        deleted = self.event_repo.delete(event_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with ID {event_id} not found.",
            )
        return {"message": f"Event {event_id} deleted successfully."}
