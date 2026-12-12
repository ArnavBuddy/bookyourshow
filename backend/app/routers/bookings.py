"""Protected Bookings API endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, status

from app.database import Database
from app.dependencies import get_current_user, get_db
from app.realtime import broadcaster
from app.repositories.booking_repo import BookingRepository
from app.repositories.event_repo import EventRepository
from app.repositories.waitlist_repo import WaitlistRepository
from app.schemas.booking import BookingResponse
from app.services.booking_service import BookingService
from app.services.waitlist_service import WaitlistService

router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


def _get_booking_service(db: Database = Depends(get_db)) -> BookingService:
    return BookingService(BookingRepository(db), EventRepository(db))


@router.get("/me", response_model=list[BookingResponse], status_code=status.HTTP_200_OK)
def get_my_bookings(
    current_user: dict[str, Any] = Depends(get_current_user),
    service: BookingService = Depends(_get_booking_service),
) -> list[BookingResponse]:
    """View all bookings belonging to the currently logged-in user."""
    return service.list_my_bookings(current_user["id"])


@router.post("/{booking_id}/cancel", response_model=BookingResponse, status_code=status.HTTP_200_OK)
def cancel_booking(
    booking_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
    service: BookingService = Depends(_get_booking_service),
) -> BookingResponse:
    """Cancel a confirmed booking before the event starts (booking owner only) and auto-notify waitlisted users."""
    cancelled = service.cancel_booking(booking_id=booking_id, current_user_id=current_user["id"])
    event_repo = EventRepository(db)
    updated_event = event_repo.find_by_id(cancelled.event_id)
    if updated_event is not None:
        seats_now = int(updated_event["seats_available"])
        notified_users = WaitlistService(WaitlistRepository(db), event_repo).notify_waitlist_for_event(
            event_id=cancelled.event_id,
            seats_available=seats_now,
            reason="cancellation",
        )
        broadcaster.publish(
            event_id=cancelled.event_id,
            seats_available=seats_now,
            action="waitlist_notified" if notified_users else "cancelled",
        )
    return cancelled
