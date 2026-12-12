"""Protected Event API endpoints including booking and seat additions."""

from typing import Any

from fastapi import APIRouter, Depends, Query, status

from app.database import Database
from app.dependencies import get_current_user, get_db, require_admin
from app.repositories.booking_repo import BookingRepository
from app.repositories.event_repo import EventRepository
from app.schemas.booking import AddSeatsRequest, BookingCreate, BookingResponse
from app.schemas.event import EventCreate, EventResponse, EventSearchFilter, EventUpdate
from app.services.booking_service import BookingService
from app.services.event_service import EventService

router = APIRouter(prefix="/api/events", tags=["Events"])


def _get_event_service(db: Database = Depends(get_db)) -> EventService:
    return EventService(EventRepository(db))


def _get_booking_service(db: Database = Depends(get_db)) -> BookingService:
    return BookingService(BookingRepository(db), EventRepository(db))


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    _admin: dict[str, Any] = Depends(require_admin),
    service: EventService = Depends(_get_event_service),
) -> EventResponse:
    """Create a new event (Admin only)."""
    return service.create_event(payload)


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
    _admin: dict[str, Any] = Depends(require_admin),
    service: EventService = Depends(_get_event_service),
) -> EventResponse:
    """Update an existing event's details (Admin only)."""
    return service.update_event(event_id, payload)


@router.delete("/{event_id}", status_code=status.HTTP_200_OK)
def delete_event(
    event_id: int,
    _admin: dict[str, Any] = Depends(require_admin),
    service: EventService = Depends(_get_event_service),
) -> dict[str, str]:
    """Delete an event by ID (Admin only)."""
    return service.delete_event(event_id)


@router.post("/{event_id}/book", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def book_event_tickets(
    event_id: int,
    payload: BookingCreate,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: BookingService = Depends(_get_booking_service),
) -> BookingResponse:
    """Book one or more tickets for an upcoming event."""
    return service.book_tickets(event_id=event_id, user_id=current_user["id"], payload=payload)


@router.post("/{event_id}/add-seats", response_model=EventResponse, status_code=status.HTTP_200_OK)
def add_event_seats(
    event_id: int,
    payload: AddSeatsRequest,
    _admin: dict[str, Any] = Depends(require_admin),
    service: BookingService = Depends(_get_booking_service),
) -> EventResponse:
    """Add additional seats to an existing event (Admin only)."""
    return service.add_seats(event_id=event_id, payload=payload)
