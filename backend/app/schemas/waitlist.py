"""Waitlist and notification Pydantic schemas."""

from typing import Literal

from pydantic import BaseModel


class WaitlistEntryResponse(BaseModel):
    """Waitlist enrollment details returned to the user."""

    id: int
    event_id: int
    event_code: str
    event_name: str
    event_venue: str
    event_date_time: str
    seats_available: int
    status: Literal["waiting", "notified"]
    position: int | None = None
    created_at: str
    notified_at: str | None = None


class NotificationResponse(BaseModel):
    """In-app notification emitted when waitlisted tickets become available."""

    id: int
    event_id: int
    event_code: str
    event_name: str
    message: str
    is_read: bool
    created_at: str
