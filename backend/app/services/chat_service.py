"""Event enquiry and guided ticket booking assistant powered by free-tier Gemini API with deterministic fallback."""

import json
import re
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

from app.config import settings
from app.schemas.booking import BookingResponse
from app.schemas.chat import BookingProposal, ChatResponse
from app.schemas.event import EventResponse
from app.services.booking_service import BookingService
from app.services.event_service import EventService

CATEGORIES = ("concert", "conference", "sports", "theatre")


class ChatService:
    """Answers event FAQs, checks user bookings, and guides step-by-step ticket bookings."""

    def __init__(self, event_service: EventService, booking_service: BookingService) -> None:
        self.event_service = event_service
        self.booking_service = booking_service

    def handle_message(self, user: dict[str, Any], message: str) -> ChatResponse:
        text = message.strip()
        lower = text.lower()
        upcoming_events = self.event_service.list_upcoming_events(include_past=False)
        my_bookings = self.booking_service.list_my_bookings(user["id"])

        # 1. Guided booking intent (always validated deterministically against live inventory)
        if re.search(r"\b(book|buy|reserve)\b", lower):
            return self._handle_booking_intent(text, upcoming_events)

        # 2. If free-tier GEMINI_API_KEY is configured, answer conversationally grounded on live DB data
        if settings.gemini_api_key:
            try:
                gemini_reply = self._call_gemini_api(
                    user_name=user["name"],
                    message=text,
                    events=upcoming_events,
                    bookings=my_bookings,
                )
                if gemini_reply:
                    return ChatResponse(
                        reply=gemini_reply,
                        mode="gemini",
                        suggested_prompts=self._default_suggestions(upcoming_events),
                    )
            except Exception:
                # Fall back cleanly to deterministic local assistant on API/network/quota failure
                pass

        # 3. Deterministic local assistant (works offline / without an API key)
        if re.search(r"\b(my bookings?|my tickets?|reservations?|what did i book)\b", lower):
            return self._reply_my_bookings(my_bookings)

        return self._reply_event_enquiries(lower, upcoming_events)

    def _handle_booking_intent(
        self,
        text: str,
        events: list[EventResponse],
    ) -> ChatResponse:
        if not events:
            return ChatResponse(
                reply="There are currently no upcoming events available to book.",
                mode="local",
                suggested_prompts=["Show my bookings"],
            )

        matched_event = self._match_event_from_text(text, events)
        if matched_event is None:
            event_list = "\n".join(
                f"- {ev.event_code}: {ev.name} (₹{ev.ticket_price:,.2f}, {ev.seats_available} seats)"
                for ev in events[:5]
            )
            return ChatResponse(
                reply=(
                    "Which event would you like to book? Reply with the event code or name and ticket count, "
                    f"for example: \"Book 2 tickets for {events[0].event_code}\".\n\n{event_list}"
                ),
                mode="local",
                suggested_prompts=[f"Book 2 tickets for {events[0].event_code}", "Show my bookings"],
            )

        if matched_event.seats_available <= 0:
            return ChatResponse(
                reply=(
                    f"{matched_event.name} ({matched_event.event_code}) is currently sold out. "
                    "You can click 'Join Waitlist' on its event card to get auto-notified if seats open up!"
                ),
                mode="local",
                suggested_prompts=["Show upcoming events", "Show my bookings"],
            )

        qty_match = re.search(r"\b(\d+)\s*(?:ticket|tickets|seat|seats)?\b", text.lower())
        tickets = int(qty_match.group(1)) if qty_match else 1
        if tickets < 1:
            return ChatResponse(
                reply="Please specify at least 1 whole ticket to book.",
                mode="local",
                suggested_prompts=[f"Book 1 ticket for {matched_event.event_code}"],
            )
        if tickets > matched_event.seats_available:
            return ChatResponse(
                reply=(
                    f"Only {matched_event.seats_available} seat(s) are currently available for "
                    f"{matched_event.name} ({matched_event.event_code}). Please choose up to "
                    f"{matched_event.seats_available} ticket(s)."
                ),
                mode="local",
                suggested_prompts=[
                    f"Book {matched_event.seats_available} tickets for {matched_event.event_code}"
                ],
            )

        total_price = round(matched_event.ticket_price * tickets, 2)
        proposal = BookingProposal(
            event_id=matched_event.id,
            event_code=matched_event.event_code,
            event_name=matched_event.name,
            venue=matched_event.venue,
            date_time=matched_event.date_time,
            tickets=tickets,
            unit_price=matched_event.ticket_price,
            total_price=total_price,
            seats_available=matched_event.seats_available,
        )
        return ChatResponse(
            reply=(
                f"Ready to book {tickets} ticket{'s' if tickets > 1 else ''} for "
                f"{matched_event.name} ({matched_event.event_code}) at {matched_event.venue} "
                f"for ₹{total_price:,.2f}. Click Confirm Booking below to complete your reservation."
            ),
            mode="local",
            booking_proposal=proposal,
            suggested_prompts=["Show my bookings", "Show upcoming events"],
        )

    @staticmethod
    def _match_event_from_text(text: str, events: list[EventResponse]) -> EventResponse | None:
        lower = text.lower()
        # Exact event_code match first
        for ev in events:
            if ev.event_code.lower() in lower:
                return ev
        # Name substring match
        for ev in events:
            if ev.name.lower() in lower:
                return ev
        # Partial keyword overlap on event name
        words = {w for w in re.findall(r"[a-z0-9]+", lower) if len(w) >= 4}
        best_match: EventResponse | None = None
        best_score = 0
        for ev in events:
            ev_words = {w for w in re.findall(r"[a-z0-9]+", ev.name.lower()) if len(w) >= 4}
            score = len(words & ev_words)
            if score > best_score:
                best_score = score
                best_match = ev
        return best_match if best_score > 0 else None

    @staticmethod
    def _reply_my_bookings(bookings: list[BookingResponse]) -> ChatResponse:
        if not bookings:
            return ChatResponse(
                reply="You don't have any bookings yet. Ask me about upcoming events to find one to book!",
                mode="local",
                suggested_prompts=["Show upcoming events", "What concerts are available?"],
            )
        lines = []
        for b in bookings[:6]:
            lines.append(
                f"- #{b.id} {b.event_name} ({b.event_code}): {b.tickets} ticket(s), "
                f"₹{b.total_price:,.2f} [{b.status.upper()}]"
            )
        return ChatResponse(
            reply="Here are your recent bookings:\n" + "\n".join(lines),
            mode="local",
            suggested_prompts=["Show upcoming events", "What concerts are available?"],
        )

    def _reply_event_enquiries(
        self,
        lower: str,
        events: list[EventResponse],
    ) -> ChatResponse:
        if not events:
            return ChatResponse(
                reply="There are no upcoming events scheduled right now. Check back soon!",
                mode="local",
                suggested_prompts=["Show my bookings"],
            )

        # Check if user asked about a specific event
        specific = self._match_event_from_text(lower, events)
        if specific is not None:
            status_text = (
                "Sold Out (Waitlist open)"
                if specific.seats_available == 0
                else f"{specific.seats_available} seats available"
            )
            return ChatResponse(
                reply=(
                    f"{specific.name} ({specific.event_code}) — {specific.category.title()} at "
                    f"{specific.venue} on {specific.date_time}. Ticket price: ₹{specific.ticket_price:,.2f} "
                    f"({status_text})."
                ),
                mode="local",
                suggested_prompts=[
                    f"Book 2 tickets for {specific.event_code}",
                    "Show upcoming events",
                ],
            )

        # Filter by category if mentioned
        filtered = events
        matched_category = next((c for c in CATEGORIES if c in lower), None)
        if matched_category:
            filtered = [ev for ev in events if ev.category.lower() == matched_category]

        if not filtered:
            return ChatResponse(
                reply=f"I couldn't find any upcoming {matched_category} events right now.",
                mode="local",
                suggested_prompts=["Show upcoming events", "Show my bookings"],
            )

        lines = [
            f"- {ev.name} ({ev.event_code}) · {ev.venue} · ₹{ev.ticket_price:,.2f} · "
            f"{'Sold Out' if ev.seats_available == 0 else f'{ev.seats_available} seats left'}"
            for ev in filtered[:6]
        ]
        heading = (
            f"Upcoming {matched_category} events:"
            if matched_category
            else f"Here are {len(filtered)} upcoming event(s):"
        )
        return ChatResponse(
            reply=f"{heading}\n" + "\n".join(lines),
            mode="local",
            suggested_prompts=[
                f"Book 2 tickets for {filtered[0].event_code}",
                "Show my bookings",
            ],
        )

    @staticmethod
    def _default_suggestions(events: list[EventResponse]) -> list[str]:
        if events:
            return [f"Book 2 tickets for {events[0].event_code}", "Show my bookings"]
        return ["Show my bookings"]

    @staticmethod
    def _call_gemini_api(
        *,
        user_name: str,
        message: str,
        events: list[EventResponse],
        bookings: list[BookingResponse],
    ) -> str:
        """Call Google Gemini API (Free Tier) grounded strictly on live events and user bookings."""
        events_summary = [
            {
                "event_code": e.event_code,
                "name": e.name,
                "category": e.category,
                "venue": e.venue,
                "date_time": e.date_time,
                "ticket_price_inr": e.ticket_price,
                "seats_available": e.seats_available,
            }
            for e in events[:15]
        ]
        bookings_summary = [
            {
                "booking_id": b.id,
                "event_code": b.event_code,
                "event_name": b.event_name,
                "tickets": b.tickets,
                "total_price_inr": b.total_price,
                "status": b.status,
            }
            for b in bookings[:10]
        ]

        system_instruction = (
            "You are StagePass Assistant, a concise and helpful event ticket booking assistant. "
            "Answer ONLY using the provided JSON data for upcoming events and the logged-in user's bookings. "
            "Never invent events, prices, or seat counts. Format prices in INR (₹). "
            "If the user wants to book tickets, tell them to type 'Book <count> tickets for <EVENT_CODE>' "
            "so the booking confirmation card appears."
        )
        user_prompt = (
            f"Logged-in User: {user_name}\n"
            f"Upcoming Events JSON: {json.dumps(events_summary)}\n"
            f"User Bookings JSON: {json.dumps(bookings_summary)}\n\n"
            f"User Question: {message}"
        )

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
        )
        payload = json.dumps(
            {
                "system_instruction": {"parts": [{"text": system_instruction}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300},
            }
        ).encode("utf-8")

        req = urllib_request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib_request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib_error.URLError as exc:
            raise RuntimeError(f"Gemini API request failed: {exc}") from exc

        candidates = body.get("candidates") or []
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts).strip()
