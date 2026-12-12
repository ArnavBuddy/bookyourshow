"""Event enquiry and guided booking assistant with automatic free-tier Gemini multi-model failover."""

import json
import re
import time
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

from app.config import settings
from app.schemas.booking import BookingResponse
from app.schemas.chat import BookingProposal, ChatResponse
from app.schemas.event import EventResponse
from app.services.booking_service import BookingService
from app.services.event_service import EventService

CATEGORY_SYNONYMS: dict[str, tuple[str, ...]] = {
    "concert": ("concert", "concerts", "music", "musical", "live show", "jazz", "symphony", "singer"),
    "conference": ("conference", "conferences", "summit", "workshop", "tech", "ai", "developer"),
    "sports": ("sport", "sports", "cricket", "t20", "match", "tournament", "football", "game"),
    "theatre": ("theatre", "theater", "play", "drama", "stage"),
}

# Tracks temporarily rate-limited models (model_name -> monotonic timestamp until cooldown expires)
_MODEL_COOLDOWN_UNTIL: dict[str, float] = {}
_RATE_LIMIT_COOLDOWN_SECONDS = 60.0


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

        # 2. If free-tier GEMINI_API_KEY is configured, auto-select across free Gemini models with failover
        if settings.gemini_api_key:
            reply, used_model = self._try_gemini_models_with_failover(
                user_name=user["name"],
                message=text,
                events=upcoming_events,
                bookings=my_bookings,
            )
            if reply and used_model:
                return ChatResponse(
                    reply=reply,
                    mode="gemini",
                    model_used=used_model,
                    suggested_prompts=self._default_suggestions(upcoming_events),
                )

        # 3. Smart deterministic local fallback (handles offline mode or exhausted quotas)
        if re.search(r"\b(my bookings?|my tickets?|reservations?|what did i book)\b", lower):
            return self._reply_my_bookings(my_bookings)

        return self._reply_event_enquiries(lower, upcoming_events)

    def _try_gemini_models_with_failover(
        self,
        *,
        user_name: str,
        message: str,
        events: list[EventResponse],
        bookings: list[BookingResponse],
    ) -> tuple[str | None, str | None]:
        """Try configured free-tier Gemini models in order, skipping recently rate-limited models."""
        now = time.monotonic()
        configured = list(settings.gemini_models)
        healthy = [m for m in configured if _MODEL_COOLDOWN_UNTIL.get(m, 0.0) <= now]
        cooldown_models = [m for m in configured if m not in healthy]
        # Prefer healthy models first; only retry cooled-down models if all healthy ones fail
        ordered_candidates = healthy + cooldown_models

        for model_name in ordered_candidates:
            try:
                reply = self._call_gemini_model(
                    model_name=model_name,
                    user_name=user_name,
                    message=message,
                    events=events,
                    bookings=bookings,
                )
                if reply:
                    _MODEL_COOLDOWN_UNTIL.pop(model_name, None)
                    return reply, model_name
            except Exception as exc:
                err_str = str(exc).lower()
                if any(tok in err_str for tok in ("429", "quota", "resource exhausted", "503", "limit")):
                    _MODEL_COOLDOWN_UNTIL[model_name] = time.monotonic() + _RATE_LIMIT_COOLDOWN_SECONDS
                continue
        return None, None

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
                suggested_prompts=["Show upcoming events", "Show my bookings"],
            )

        qty_match = re.search(r"\b(\d+)\s*(?:ticket|tickets|seat|seats)?\b", text.lower())
        tickets = int(qty_match.group(1)) if qty_match else 1
        if tickets < 1:
            return ChatResponse(
                reply="Please specify at least 1 whole ticket to book.",
                mode="local",
                model_used="local-engine",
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
        ignore = {"list", "show", "upcoming", "ongoing", "events", "event", "tickets", "ticket", "available", "under", "below", "cheap", "cheapest"}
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
                suggested_prompts=["Show my bookings"],
            )

        filtered = list(events)
        applied_filters: list[str] = []

        # 1. Category filter (handles singular/plural & synonyms like "sport", "music", "tech")
        matched_category = self._detect_category(lower)
        if matched_category:
            filtered = [ev for ev in filtered if ev.category.lower() == matched_category]
            applied_filters.append(matched_category)

        # 2. Max price filter ("under 2000", "below ₹1500", "less than 1000")
        max_price_match = re.search(r"(?:under|below|less than|<=?)\s*₹?\s*(\d+(?:\.\d+)?)", lower)
        if max_price_match:
            max_price = float(max_price_match.group(1))
            filtered = [ev for ev in filtered if ev.ticket_price <= max_price]
            applied_filters.append(f"under ₹{max_price:,.0f}")

        # 3. Sold out / available only filters
        if "sold out" in lower or "waitlist" in lower:
            filtered = [ev for ev in filtered if ev.seats_available == 0]
            applied_filters.append("sold-out")

        # 4. City / venue keyword match
        venue_tokens = {
            w
            for ev in events
            for w in re.findall(r"[a-z]{4,}", ev.venue.lower())
            if w not in {"stadium", "arena", "centre", "center", "theatre", "hall", "international", "exhibition", "amphitheatre"}
        }
        matched_city = next((tok for tok in venue_tokens if re.search(rf"\b{re.escape(tok)}\b", lower)), None)
        if matched_city:
            filtered = [ev for ev in filtered if matched_city in ev.venue.lower()]
            applied_filters.append(f"in {matched_city.title()}")

        # 5. If no filter matched, check for a specific event mention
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
    def _call_gemini_model(
        *,
        model_name: str,
        user_name: str,
        message: str,
        events: list[EventResponse],
        bookings: list[BookingResponse],
    ) -> str:
        """Call a specific Google Gemini free-tier model grounded strictly on live DB records."""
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
            for e in events[:20]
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
            for b in bookings[:15]
        ]

        system_instruction = (
            "You are StagePass Assistant, a concise, accurate, and friendly event ticket booking assistant. "
            "Answer the user's specific question directly using ONLY the provided JSON data for upcoming events "
            "and the logged-in user's bookings. Filter and summarize strictly according to what the user asked "
            "(category, city, budget, availability, or specific event). Never dump all events if the user asked "
            "for a subset. Never invent events, prices, or seat counts. Format prices in INR (₹). "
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
            f"{model_name}:generateContent?key={settings.gemini_api_key}"
        )
        payload = json.dumps(
            {
                "system_instruction": {"parts": [{"text": system_instruction}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 350},
            }
        ).encode("utf-8")

        req = urllib_request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib_request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib_error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"HTTP {exc.code} from {model_name}: {detail}") from exc
        except urllib_error.URLError as exc:
            raise RuntimeError(f"Gemini API request failed for {model_name}: {exc}") from exc

        candidates = body.get("candidates") or []
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts).strip()
