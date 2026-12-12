"""Business logic for sold-out event waitlists and auto-notifications."""

from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.repositories.event_repo import EventRepository
from app.repositories.waitlist_repo import WaitlistRepository
from app.schemas.waitlist import NotificationResponse, WaitlistEntryResponse


class WaitlistService:
    """Enforces waitlist enrollment rules and triggers seat-availability notifications."""

    def __init__(self, waitlist_repo: WaitlistRepository, event_repo: EventRepository) -> None:
        self.waitlist_repo = waitlist_repo
        self.event_repo = event_repo

    def join_waitlist(self, event_id: int, user_id: int) -> WaitlistEntryResponse:
        event = self.event_repo.find_by_id(event_id)
        if event is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")

        event_dt = datetime.fromisoformat(event["date_time"])
        if event_dt.tzinfo is None:
            event_dt = event_dt.replace(tzinfo=timezone.utc)
        if event_dt <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot join waitlist for an event that has already started.",
            )

        if int(event["seats_available"]) > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Seats are currently available for this event. Book directly instead.",
            )

        existing = self.waitlist_repo.find_active_entry(user_id=user_id, event_id=event_id)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You are already on the waitlist for this event.",
            )

        entry = self.waitlist_repo.join(user_id=user_id, event_id=event_id)
        return WaitlistEntryResponse(**entry)

    def leave_waitlist(self, event_id: int, user_id: int) -> dict[str, str]:
        removed = self.waitlist_repo.leave(user_id=user_id, event_id=event_id)
        if not removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active waitlist entry found for this event.",
            )
        return {"message": "Removed from event waitlist."}

    def list_my_waitlist(self, user_id: int) -> list[WaitlistEntryResponse]:
        rows = self.waitlist_repo.list_by_user(user_id)
        return [WaitlistEntryResponse(**row) for row in rows]

    def notify_waitlist_for_event(
        self,
        event_id: int,
        seats_available: int,
        reason: str = "cancellation",
    ) -> list[int]:
        if seats_available <= 0:
            return []
        event = self.event_repo.find_by_id(event_id)
        if event is None:
            return []
        return self.waitlist_repo.notify_waiting_for_event(
            event_id=event_id,
            event_name=event["name"],
            seats_available=seats_available,
            reason=reason,
        )

    def list_my_notifications(self, user_id: int) -> list[NotificationResponse]:
        rows = self.waitlist_repo.list_notifications(user_id)
        return [NotificationResponse(**row) for row in rows]

    def mark_notification_read(self, notification_id: int, user_id: int) -> NotificationResponse:
        updated = self.waitlist_repo.mark_notification_read(
            notification_id=notification_id,
            user_id=user_id,
        )
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found.",
            )
        return NotificationResponse(**updated)
