"""Protected Event API endpoints including booking, seat additions, audit logging, waitlist notifications, and live SSE stream."""

import asyncio
from typing import Any, AsyncIterator

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import StreamingResponse

from app.database import Database
from app.dependencies import get_current_user, get_db, require_admin
from app.realtime import broadcaster
from app.repositories.audit_repo import AuditLogRepository
from app.repositories.booking_repo import BookingRepository
from app.repositories.event_repo import EventRepository
from app.repositories.waitlist_repo import WaitlistRepository
from app.schemas.booking import AddSeatsRequest, BookingCreate, BookingResponse
from app.schemas.event import EventCreate, EventResponse, EventSearchFilter, EventUpdate
from app.services.booking_service import BookingService
from app.services.event_service import EventService
from app.services.waitlist_service import WaitlistService

router = APIRouter(prefix="/api/events", tags=["Events"])


def _get_event_service(db: Database = Depends(get_db)) -> EventService:
    return EventService(EventRepository(db))


def _get_booking_service(db: Database = Depends(get_db)) -> BookingService:
    return BookingService(BookingRepository(db), EventRepository(db))


@router.get("/stream", status_code=status.HTTP_200_OK)
async def stream_seat_updates(request: Request) -> StreamingResponse:
    """Server-Sent Events (SSE) stream pushing real-time seat availability changes."""
    queue = broadcaster.subscribe()

    async def event_generator() -> AsyncIterator[str]:
        try:
            yield "event: connected\ndata: {\"status\": \"live\"}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    payload = await asyncio.wait_for(queue.get(), timeout=25.0)
                    yield f"event: seat_update\ndata: {payload}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            broadcaster.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    admin: dict[str, Any] = Depends(require_admin),
    db: Database = Depends(get_db),
    service: EventService = Depends(_get_event_service),
) -> EventResponse:
    """Create a new event (Admin only)."""
    created = service.create_event(payload)
    AuditLogRepository(db).record(
        actor=admin,
        action="EVENT_CREATED",
        target_type="event",
        target_id=created.id,
        details=f"Created {created.event_code} ({created.name}) with {created.seats_available} seats",
    )
    return created


@router.get("", response_model=list[EventResponse], status_code=status.HTTP_200_OK)
def list_events(
    include_past: bool = Query(default=False, description="Include past events (for admin views)"),
    _user: dict[str, Any] = Depends(get_current_user),
    service: EventService = Depends(_get_event_service),
) -> list[EventResponse]:
    """View a list of all upcoming events."""
    return service.list_upcoming_events(include_past=include_past)


@router.get("/search", response_model=list[EventResponse], status_code=status.HTTP_200_OK)
def search_events(
    name: str | None = Query(default=None),
    venue: str | None = Query(default=None),
    category: str | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    include_past: bool = Query(default=False),
    _user: dict[str, Any] = Depends(get_current_user),
    service: EventService = Depends(_get_event_service),
) -> list[EventResponse]:
    """Search for events by name, venue, category, date range, or price range."""
    filters = EventSearchFilter(
        name=name,
        venue=venue,
        category=category,
        start_date=start_date,
        end_date=end_date,
        min_price=min_price,
        max_price=max_price,
        include_past=include_past,
    )
    return service.search_events(filters)


@router.put("/{event_id}", response_model=EventResponse, status_code=status.HTTP_200_OK)
def update_event(
    event_id: int,
    payload: EventUpdate,
    admin: dict[str, Any] = Depends(require_admin),
    db: Database = Depends(get_db),
    service: EventService = Depends(_get_event_service),
) -> EventResponse:
    """Update an existing event's details (Admin only)."""
    updated = service.update_event(event_id, payload)
    AuditLogRepository(db).record(
        actor=admin,
        action="EVENT_UPDATED",
        target_type="event",
        target_id=updated.id,
        details=f"Updated {updated.event_code} ({updated.name})",
    )
    return updated


@router.delete("/{event_id}", status_code=status.HTTP_200_OK)
def delete_event(
    event_id: int,
    admin: dict[str, Any] = Depends(require_admin),
    db: Database = Depends(get_db),
    service: EventService = Depends(_get_event_service),
) -> dict[str, str]:
    """Delete an event by ID (Admin only)."""
    result = service.delete_event(event_id)
    AuditLogRepository(db).record(
        actor=admin,
        action="EVENT_DELETED",
        target_type="event",
        target_id=event_id,
        details=f"Deleted event #{event_id}",
    )
    return result


@router.post("/{event_id}/book", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def book_event_tickets(
    event_id: int,
    payload: BookingCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
    service: BookingService = Depends(_get_booking_service),
) -> BookingResponse:
    """Book one or more tickets for an upcoming event."""
    booking = service.book_tickets(event_id=event_id, user_id=current_user["id"], payload=payload)
    updated_event = EventRepository(db).find_by_id(event_id)
    if updated_event is not None:
        broadcaster.publish(
            event_id=event_id,
            seats_available=int(updated_event["seats_available"]),
            action="booked",
        )
    return booking


@router.post("/{event_id}/add-seats", response_model=EventResponse, status_code=status.HTTP_200_OK)
def add_event_seats(
    event_id: int,
    payload: AddSeatsRequest,
    admin: dict[str, Any] = Depends(require_admin),
    db: Database = Depends(get_db),
    service: BookingService = Depends(_get_booking_service),
) -> EventResponse:
    """Add additional seats to an existing event (Admin only) and auto-notify waitlisted users."""
    updated = service.add_seats(event_id=event_id, payload=payload)
    AuditLogRepository(db).record(
        actor=admin,
        action="SEATS_ADDED",
        target_type="event",
        target_id=updated.id,
        details=f"Added {payload.seats} seats to {updated.event_code} (now {updated.seats_available} available)",
    )
    notified_users = WaitlistService(
        WaitlistRepository(db), EventRepository(db)
    ).notify_waitlist_for_event(
        event_id=updated.id,
        seats_available=updated.seats_available,
        reason="seats_added",
    )
    broadcaster.publish(
        event_id=updated.id,
        seats_available=updated.seats_available,
        action="waitlist_notified" if notified_users else "seats_added",
    )
    return updated
