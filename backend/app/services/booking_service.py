"""Booking business logic enforcing ticket, past-event, and cancellation rules."""

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status

from app.repositories.booking_repo import BookingRepository
from app.repositories.event_repo import EventRepository
from app.schemas.booking import AddSeatsRequest, BookingCreate, BookingResponse
from app.schemas.event import EventResponse, normalize_utc_iso


class BookingService:
    """Enforces booking, seat addition, and cancellation invariants."""

    def __init__(self, booking_repo: BookingRepository, event_repo: EventRepository) -> None:
        self.booking_repo = booking_repo
        self.event_repo = event_repo

    @staticmethod
    def _utc_now_iso() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    @classmethod
    def _has_started(cls, event_date_time: str) -> bool:
        return normalize_utc_iso(event_date_time) <= cls._utc_now_iso()

    @classmethod
    def _to_booking_response(cls, row: dict[str, Any]) -> BookingResponse:
        can_cancel = row["status"] == "confirmed" and not cls._has_started(row["event_date_time"])
        return BookingResponse(**row, can_cancel=can_cancel)

    def book_tickets(self, event_id: int, user_id: int, payload: BookingCreate) -> BookingResponse:
        event = self.event_repo.find_by_id(event_id)
        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with ID {event_id} not found.",
            )

        if self._has_started(event["date_time"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot book tickets for a past event or an event that has already started.",
            )

        if payload.tickets > event["seats_available"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only {event['seats_available']} seat(s) available; requested {payload.tickets}.",
            )

        created = self.booking_repo.create_booking_atomic(
            user_id=user_id,
            event_id=event_id,
            tickets=payload.tickets,
            unit_price=event["ticket_price"],
            booked_at=self._utc_now_iso(),
        )
        if created is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Not enough seats available to complete this booking.",
            )
        return self._to_booking_response(created)

    def add_seats(self, event_id: int, payload: AddSeatsRequest) -> EventResponse:
        updated = self.booking_repo.add_seats_atomic(event_id=event_id, seats=payload.seats)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Event with ID {event_id} not found.",
            )
        return EventResponse(**updated)

    def list_my_bookings(self, user_id: int) -> list[BookingResponse]:
        rows = self.booking_repo.list_by_user(user_id)
        return [self._to_booking_response(row) for row in rows]

    def cancel_booking(self, booking_id: int, current_user_id: int) -> BookingResponse:
        booking = self.booking_repo.find_by_id(booking_id)
        if booking is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Booking with ID {booking_id} not found.",
            )

        if booking["user_id"] != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the user who created this booking can cancel it.",
            )

        if booking["status"] == "cancelled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This booking has already been cancelled.",
            )

        if self._has_started(booking["event_date_time"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot cancel a booking after the event has already started.",
            )

        cancelled = self.booking_repo.cancel_booking_atomic(booking_id)
        if cancelled is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Booking could not be cancelled because it is no longer confirmed.",
            )
        return self._to_booking_response(cancelled)
