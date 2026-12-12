"""Protected AI Chatbot endpoint for event enquiries, booking checks, and guided reservations."""

from typing import Any

from fastapi import APIRouter, Depends, status

from app.database import Database
from app.dependencies import get_current_user, get_db
from app.repositories.booking_repo import BookingRepository
from app.repositories.event_repo import EventRepository
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.booking_service import BookingService
from app.services.chat_service import ChatService
from app.services.event_service import EventService

router = APIRouter(prefix="/api/chat", tags=["Chatbot"])


def _get_chat_service(db: Database = Depends(get_db)) -> ChatService:
    event_repo = EventRepository(db)
    return ChatService(
        event_service=EventService(event_repo),
        booking_service=BookingService(BookingRepository(db), event_repo),
    )


@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
def chat_with_assistant(
    payload: ChatRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: ChatService = Depends(_get_chat_service),
) -> ChatResponse:
    """Answer event enquiries, inspect user bookings, or prepare a guided ticket booking."""
    return service.handle_message(user=current_user, message=payload.message)
