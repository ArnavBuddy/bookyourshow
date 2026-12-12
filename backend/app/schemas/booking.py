"""Booking and seat-management Pydantic schemas."""

from typing import Literal

from pydantic import BaseModel, Field, StrictInt


class BookingCreate(BaseModel):
    """Payload for POST /api/events/:id/book."""

    tickets: StrictInt = Field(..., ge=1, description="Whole number of tickets (>= 1)")


class AddSeatsRequest(BaseModel):
    """Payload for POST /api/events/:id/add-seats."""

    seats: StrictInt = Field(..., ge=1, description="Whole number of seats to add (>= 1)")


class BookingResponse(BaseModel):
    """Public booking record with joined event context."""

    id: int
    user_id: int
    event_id: int
    event_code: str
    event_name: str
    event_venue: str
    event_category: str
    event_date_time: str
    tickets: int
    unit_price: float
    total_price: float
    booked_at: str
    status: Literal["confirmed", "cancelled"]
    can_cancel: bool
