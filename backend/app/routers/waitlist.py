"""Protected Waitlist and Notification API endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, status

from app.database import Database
from app.dependencies import get_current_user, get_db
from app.repositories.event_repo import EventRepository
from app.repositories.waitlist_repo import WaitlistRepository
from app.schemas.waitlist import NotificationResponse, WaitlistEntryResponse
from app.services.waitlist_service import WaitlistService

router = APIRouter(tags=["Waitlist & Notifications"])


def _get_waitlist_service(db: Database = Depends(get_db)) -> WaitlistService:
    return WaitlistService(WaitlistRepository(db), EventRepository(db))


@router.post(
    "/api/events/{event_id}/waitlist",
    response_model=WaitlistEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
def join_event_waitlist(
    event_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: WaitlistService = Depends(_get_waitlist_service),
) -> WaitlistEntryResponse:
    """Join the waitlist for a sold-out upcoming event."""
    return service.join_waitlist(event_id=event_id, user_id=current_user["id"])


@router.delete("/api/events/{event_id}/waitlist", status_code=status.HTTP_200_OK)
def leave_event_waitlist(
    event_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: WaitlistService = Depends(_get_waitlist_service),
) -> dict[str, str]:
    """Leave an active waitlist entry for an event."""
    return service.leave_waitlist(event_id=event_id, user_id=current_user["id"])


@router.get(
    "/api/waitlist/me",
    response_model=list[WaitlistEntryResponse],
    status_code=status.HTTP_200_OK,
)
def get_my_waitlist(
    current_user: dict[str, Any] = Depends(get_current_user),
    service: WaitlistService = Depends(_get_waitlist_service),
) -> list[WaitlistEntryResponse]:
    """List all waitlist entries for the currently logged-in user."""
    return service.list_my_waitlist(current_user["id"])


@router.get(
    "/api/notifications/me",
    response_model=list[NotificationResponse],
    status_code=status.HTTP_200_OK,
)
def get_my_notifications(
    current_user: dict[str, Any] = Depends(get_current_user),
    service: WaitlistService = Depends(_get_waitlist_service),
) -> list[NotificationResponse]:
    """List seat-availability notifications for the currently logged-in user."""
    return service.list_my_notifications(current_user["id"])


@router.post(
    "/api/notifications/{notification_id}/read",
    response_model=NotificationResponse,
    status_code=status.HTTP_200_OK,
)
def mark_notification_read(
    notification_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: WaitlistService = Depends(_get_waitlist_service),
) -> NotificationResponse:
    """Mark one of the current user's notifications as read."""
    return service.mark_notification_read(
        notification_id=notification_id,
        user_id=current_user["id"],
    )
