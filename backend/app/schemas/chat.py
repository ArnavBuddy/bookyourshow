"""Chatbot request and response Pydantic schemas."""

from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """User message submitted to the BookYourShow assistant."""

    message: str = Field(..., min_length=1, max_length=1000)


class BookingProposal(BaseModel):
    """Structured booking confirmation payload returned before calling POST /api/events/:id/book."""

    event_id: int
    event_code: str
    event_name: str
    venue: str
    date_time: str
    tickets: int
    unit_price: float
    total_price: float
    seats_available: int


class ChatResponse(BaseModel):
    """Assistant reply with active provider/model routing metadata, optional booking proposal, and suggestions."""

    reply: str
    mode: Literal["gemini", "groq", "local"]
    model_used: str = "local-engine"
    route: Literal["simple", "complex", "booking", "local"] = "local"
    fallback_used: bool = False
    booking_proposal: BookingProposal | None = None
    suggested_prompts: list[str] = Field(default_factory=list)
