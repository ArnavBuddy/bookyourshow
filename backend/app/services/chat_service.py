"""Event enquiry and guided booking assistant powered by the Multi-Agent LLM Router (Gemini + Groq)."""

import re
from typing import Any

from app.schemas.booking import BookingResponse
from app.schemas.chat import BookingProposal, ChatResponse
from app.schemas.event import EventResponse
from app.services.booking_service import BookingService
from app.services.event_service import EventService
from app.services.llm_router import LLMRouter

CATEGORY_SYNONYMS: dict[str, tuple[str, ...]] = {
    "concert": ("concert", "concerts", "music", "musical", "live show", "jazz", "symphony", "singer"),
    "conference": ("conference", "conferences", "summit", "workshop", "tech", "ai", "developer"),
    "sports": ("sport", "sports", "cricket", "t20", "match", "tournament", "football", "game"),
    "theatre": ("theatre", "theater", "play", "drama", "stage"),
}


class ChatService:
    """Orchestrates guided booking validation, multi-agent LLM routing (Gemini + Groq), and local fallback."""

    def __init__(
        self,
        event_service: EventService,
        booking_service: BookingService,
        llm_router: LLMRouter | None = None,
    ) -> None:
        self.event_service = event_service
        self.booking_service = booking_service
        self.llm_router = llm_router or LLMRouter()

    def handle_message(self, user: dict[str, Any], message: str) -> ChatResponse:
        text = message.strip()
        lower = text.lower()
        upcoming_events = self.event_service.list_upcoming_events(include_past=False)
        my_bookings = self.booking_service.list_my_bookings(user["id"])

        # 1. Guided booking agent (always validated deterministically against live inventory)
        if re.search(r"\b(book|buy|reserve)\b", lower):
            return self._handle_booking_intent(text, upcoming_events)

        # 2. Multi-Agent LLM Router (Simple: Gemini Light -> Gemini High -> Groq; Complex: Best Free Models)
        routed = self.llm_router.route_and_generate(
            user_name=user["name"],
            message=text,
            events=upcoming_events,
            bookings=my_bookings,
        )
        if routed is not None:
            return ChatResponse(
                reply=routed.reply,
                mode=routed.provider,
                model_used=routed.model_used,
                route=routed.route,
                fallback_used=routed.fallback_used,
                suggested_prompts=self._default_suggestions(upcoming_events),
            )

        # 3. Deterministic local fallback agent (offline mode or all remote quotas exhausted)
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
                model_used="local-engine",
                route="booking",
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
                model_used="local-engine",
                route="booking",
                suggested_prompts=[f"Book 2 tickets for {events[0].event_code}", "Show my bookings"],
            )

        if matched_event.seats_available <= 0:
            return ChatResponse(
                reply=(
                    f"{matched_event.name} ({matched_event.event_code}) is currently sold out. "
                    "You can click 'Join Waitlist' on its event card to get auto-notified if seats open up!"
                ),
                mode="local",
                model_used="local-engine",
                route="booking",
                suggested_prompts=["Show upcoming events", "Show my bookings"],
            )

        qty_match = re.search(r"\b(\d+)\s*(?:ticket|tickets|seat|seats)?\b", text.lower())
        tickets = int(qty_match.group(1)) if qty_match else 1
        if tickets < 1:
            return ChatResponse(
                reply="Please specify at least 1 whole ticket to book.",
                mode="local",
                model_used="local-engine",
                route="booking",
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
                model_used="local-engine",
                route="booking",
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
                f"for ₹{total_price:,.2f}. Click Confirm & Book below to complete your reservation."
            ),
            mode="local",
            model_used="local-engine",
            route="booking",
            booking_proposal=proposal,
            suggested_prompts=["Show my bookings", "Show upcoming events"],
        )

    @staticmethod
    def _match_event_from_text(text: str, events: list[EventResponse]) -> EventResponse | None:
        lower = text.lower()
        for ev in events:
            if ev.event_code.lower() in lower:
                return ev
        for ev in events:
            if ev.name.lower() in lower:
                return ev
        words = {w for w in re.findall(r"[a-z0-9]+", lower) if len(w) >= 4}
        ignore = {
            "list",
            "show",
            "upcoming",
            "ongoing",
            "events",
            "event",
            "tickets",
            "ticket",
            "available",
            "under",
            "below",
            "cheap",
            "cheapest",
        }
        words -= ignore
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
    def _detect_category(lower: str) -> str | None:
        for canonical, keywords in CATEGORY_SYNONYMS.items():
            for kw in keywords:
                if re.search(rf"\b{re.escape(kw)}\b", lower):
                    return canonical
        return None

    @staticmethod
    def _reply_my_bookings(bookings: list[BookingResponse]) -> ChatResponse:
        if not bookings:
            return ChatResponse(
                reply="You don't have any bookings yet. Ask me about upcoming events to find one to book!",
                mode="local",
                model_used="local-engine",
                route="local",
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
            model_used="local-engine",
            route="local",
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
                model_used="local-engine",
                route="local",
                suggested_prompts=["Show my bookings"],
            )

        filtered = list(events)
        applied_filters: list[str] = []

        matched_category = self._detect_category(lower)
        if matched_category:
            filtered = [ev for ev in filtered if ev.category.lower() == matched_category]
            applied_filters.append(matched_category)

        max_price_match = re.search(r"(?:under|below|less than|<=?)\s*₹?\s*(\d+(?:\.\d+)?)", lower)
        if max_price_match:
            max_price = float(max_price_match.group(1))
            filtered = [ev for ev in filtered if ev.ticket_price <= max_price]
            applied_filters.append(f"under ₹{max_price:,.0f}")

        if "sold out" in lower or "waitlist" in lower:
            filtered = [ev for ev in filtered if ev.seats_available == 0]
            applied_filters.append("sold-out")

        venue_tokens = {
            w
            for ev in events
            for w in re.findall(r"[a-z]{4,}", ev.venue.lower())
            if w
            not in {
                "stadium",
                "arena",
                "centre",
                "center",
                "theatre",
                "hall",
                "international",
                "exhibition",
                "amphitheatre",
            }
        }
        matched_city = next(
            (tok for tok in venue_tokens if re.search(rf"\b{re.escape(tok)}\b", lower)),
            None,
        )
        if matched_city:
            filtered = [ev for ev in filtered if matched_city in ev.venue.lower()]
            applied_filters.append(f"in {matched_city.title()}")

        if not applied_filters:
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
                    model_used="local-engine",
                    route="local",
                    suggested_prompts=[
                        f"Book 2 tickets for {specific.event_code}",
                        "Show upcoming events",
                    ],
                )

        if "cheapest" in lower or "lowest price" in lower:
            filtered.sort(key=lambda e: e.ticket_price)

        if not filtered:
            desc = " ".join(applied_filters) if applied_filters else "matching"
            return ChatResponse(
                reply=f"I couldn't find any upcoming {desc} events right now.",
                mode="local",
                model_used="local-engine",
                route="local",
                suggested_prompts=["Show upcoming events", "Show my bookings"],
            )

        lines = [
            f"- {ev.name} ({ev.event_code}) · {ev.venue} · ₹{ev.ticket_price:,.2f} · "
            f"{'Sold Out' if ev.seats_available == 0 else f'{ev.seats_available} seats left'}"
            for ev in filtered[:6]
        ]
        if applied_filters:
            heading = f"Matching upcoming events ({', '.join(applied_filters)}):"
        else:
            heading = f"Here are {len(filtered)} upcoming event(s):"
        return ChatResponse(
            reply=f"{heading}\n" + "\n".join(lines),
            mode="local",
            model_used="local-engine",
            route="local",
            suggested_prompts=[
                f"Book 2 tickets for {filtered[0].event_code}",
                "Show my bookings",
            ],
        )

    @staticmethod
    def _default_suggestions(events: list[EventResponse]) -> list[str]:
        if events:
            return [
                f"Compare top events under ₹2500",
                f"Book 2 tickets for {events[0].event_code}",
                "Show my bookings",
            ]
        return ["Show my bookings"]
