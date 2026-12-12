"""Event request, filter, and response schemas."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator


def normalize_utc_iso(value: str | datetime) -> str:
    """Parse an ISO 8601 datetime string or object and normalize to UTC ISO format."""
    if isinstance(value, datetime):
        dt = value
    else:
        raw = value.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.replace(microsecond=0).isoformat()


@dataclass(frozen=True)
class EventSearchFilter:
    """Immutable value object encapsulating normalized event search criteria."""

    name: str | None = None
    venue: str | None = None
    category: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    include_past: bool = False


class EventCreate(BaseModel):
    """Payload for POST /api/events."""

    event_code: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=200)
    venue: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=80)
    date_time: str
    ticket_price: float = Field(..., ge=0)
    seats_available: int = Field(..., ge=0)

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("date_time")
    @classmethod
    def validate_date_time(cls, value: str) -> str:
        try:
            return normalize_utc_iso(value)
        except ValueError as exc:
            raise ValueError("Invalid ISO 8601 date_time format") from exc


class EventUpdate(BaseModel):
    """Payload for PUT /api/events/:id (partial or full update)."""

    event_code: Optional[str] = Field(default=None, min_length=1, max_length=64)
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    venue: Optional[str] = Field(default=None, min_length=1, max_length=200)
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    date_time: Optional[str] = None
    ticket_price: Optional[float] = Field(default=None, ge=0)
    seats_available: Optional[int] = Field(default=None, ge=0)

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def strip_optional_non_empty(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned

    @field_validator("category")
    @classmethod
    def normalize_optional_category(cls, value: Optional[str]) -> Optional[str]:
        return value.lower() if value is not None else None

    @field_validator("date_time")
    @classmethod
    def validate_optional_date_time(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        try:
            return normalize_utc_iso(value)
        except ValueError as exc:
            raise ValueError("Invalid ISO 8601 date_time format") from exc


class EventResponse(BaseModel):
    """Public event representation."""

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    date_time: str
    ticket_price: float
    seats_available: int
    created_at: str
    updated_at: str
