"""Multi-agent LLM complexity router and automatic provider/model fallback engine (Gemini + Groq)."""

from dataclasses import dataclass
import json
import re
import time
from typing import Literal
from urllib import error as urllib_error
from urllib import request as urllib_request

from app.config import settings
from app.schemas.booking import BookingResponse
from app.schemas.event import EventResponse

# Tracks temporarily rate-limited (provider, model_name) pairs -> monotonic timestamp until cooldown ends
_MODEL_COOLDOWN_UNTIL: dict[tuple[str, str], float] = {}
_RATE_LIMIT_COOLDOWN_SECONDS = 60.0

_COMPLEX_INTENT_KEYWORDS = (
    "compare",
    "comparison",
    "recommend",
    "recommendation",
    "suggest",
    "plan",
    "itinerary",
    "best",
    "better",
    "worth",
    "versus",
    "vs",
    "difference",
    "budget",
    "group",
    "family",
    "friends",
    "explain",
    "why",
    "optimize",
    "rank",
    "pros",
    "cons",
    "tradeoff",
    "trade-off",
    "schedule",
    "combine",
    "decide",
    "which one",
    "value for money",
)

_MULTI_CLAUSE_CONJUNCTIONS = ("and", "or", "but", "also", "while", "whereas", "plus")


@dataclass(frozen=True)
class LLMRouteResult:
    """Result returned by the multi-agent LLM router."""

    reply: str
    provider: Literal["gemini", "groq"]
    model_used: str
    route: Literal["simple", "complex"]
    fallback_used: bool


def classify_query_complexity(message: str) -> Literal["simple", "complex"]:
    """Classify whether a user query is simple or complex to select the optimal model chain."""
    lower = message.strip().lower()
    if not lower:
        return "simple"

    # 1. Explicit analytical, comparative, recommendation, or multi-constraint planning intent
    for kw in _COMPLEX_INTENT_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", lower):
            return "complex"

    # 2. Multiple questions in a single prompt
    if lower.count("?") >= 2:
        return "complex"

    # 3. Long multi-clause queries (>= 14 words with conjunctions)
    words = re.findall(r"[a-z0-9]+", lower)
    if len(words) >= 14 and any(conj in words for conj in _MULTI_CLAUSE_CONJUNCTIONS):
        return "complex"

    return "simple"


class LLMRouter:
    """Routes simple queries to Gemini Light -> Gemini High -> Groq, and complex queries to best free models."""

    @staticmethod
    def _build_candidate_chain(complexity: Literal["simple", "complex"]) -> list[tuple[str, str]]:
        """Build ordered (provider, model_name) fallback chain based on query complexity and configured keys."""
        if complexity == "complex":
            if settings.complex_primary_provider == "groq":
                raw_chain = [
                    ("groq", settings.groq_best_model),
                    ("gemini", settings.gemini_high_model),
                    ("gemini", settings.gemini_light_model),
                    ("groq", settings.groq_fast_model),
                ]
            else:
                raw_chain = [
                    ("gemini", settings.gemini_high_model),
                    ("groq", settings.groq_best_model),
                    ("gemini", settings.gemini_light_model),
                    ("groq", settings.groq_fast_model),
                ]
        else:
            # Standard / Simple queries: Gemini Light -> Gemini High -> Groq Best -> Groq Fast
            raw_chain = [
                ("gemini", settings.gemini_light_model),
                ("gemini", settings.gemini_high_model),
                ("groq", settings.groq_best_model),
                ("groq", settings.groq_fast_model),
            ]

        available: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for provider, model in raw_chain:
            if not model:
                continue
            if provider == "gemini" and not settings.gemini_api_key:
                continue
            if provider == "groq" and not settings.groq_api_key:
                continue
            key = (provider, model)
            if key not in seen:
                seen.add(key)
                available.append(key)
        return available

    def route_and_generate(
        self,
        *,
        user_name: str,
        message: str,
        events: list[EventResponse],
        bookings: list[BookingResponse],
    ) -> LLMRouteResult | None:
        """Classify complexity and execute multi-agent fallback across Gemini and Groq free-tier models."""
        complexity = classify_query_complexity(message)
        configured_chain = self._build_candidate_chain(complexity)
        if not configured_chain:
            return None

        now = time.monotonic()
        healthy = [pair for pair in configured_chain if _MODEL_COOLDOWN_UNTIL.get(pair, 0.0) <= now]
        cooled_down = [pair for pair in configured_chain if pair not in healthy]
        ordered_candidates = healthy + cooled_down
        primary_candidate = configured_chain[0]

        system_instruction, user_prompt = self._build_grounded_prompts(
            user_name=user_name,
            message=message,
            events=events,
            bookings=bookings,
            complexity=complexity,
        )

        for provider, model_name in ordered_candidates:
            try:
                if provider == "gemini":
                    reply = self._call_gemini_model(
                        model_name=model_name,
                        system_instruction=system_instruction,
                        user_prompt=user_prompt,
                    )
                else:
                    reply = self._call_groq_model(
                        model_name=model_name,
                        system_instruction=system_instruction,
                        user_prompt=user_prompt,
                    )

                if reply:
                    _MODEL_COOLDOWN_UNTIL.pop((provider, model_name), None)
                    return LLMRouteResult(
                        reply=reply,
                        provider=provider,  # type: ignore[arg-type]
                        model_used=model_name,
                        route=complexity,
                        fallback_used=(provider, model_name) != primary_candidate,
                    )
            except Exception as exc:
                err_str = str(exc).lower()
                if any(
                    tok in err_str
                    for tok in ("429", "quota", "resource exhausted", "503", "rate limit", "limit")
                ):
                    _MODEL_COOLDOWN_UNTIL[(provider, model_name)] = (
                        time.monotonic() + _RATE_LIMIT_COOLDOWN_SECONDS
                    )
                continue

        return None

    @staticmethod
    def _build_grounded_prompts(
        *,
        user_name: str,
        message: str,
        events: list[EventResponse],
        bookings: list[BookingResponse],
        complexity: Literal["simple", "complex"],
    ) -> tuple[str, str]:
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

        reasoning_hint = (
            "The user asked a complex or comparative question: reason clearly over prices, seat counts, "
            "venues, and dates, show exact INR totals if group size/budget is mentioned, and give a crisp recommendation. "
            if complexity == "complex"
            else "Keep the answer concise and directly filtered to what the user asked. "
        )

        system_instruction = (
            "You are BookYourShow Assistant, an accurate and helpful event ticket booking assistant. "
            f"{reasoning_hint}"
            "Answer ONLY using the provided JSON data for upcoming events and the logged-in user's bookings. "
            "Never dump all events if the user asked for a specific category, city, price range, or event. "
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
        return system_instruction, user_prompt

    @staticmethod
    def _call_gemini_model(
        *,
        model_name: str,
        system_instruction: str,
        user_prompt: str,
    ) -> str:
        """Invoke Google Gemini REST API for a specific free-tier model."""
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent?key={settings.gemini_api_key}"
        )
        payload = json.dumps(
            {
                "system_instruction": {"parts": [{"text": system_instruction}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 450},
            }
        ).encode("utf-8")

        req = urllib_request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib_request.urlopen(req, timeout=12) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib_error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Gemini HTTP {exc.code} ({model_name}): {detail}") from exc
        except urllib_error.URLError as exc:
            raise RuntimeError(f"Gemini API request failed ({model_name}): {exc}") from exc

        candidates = body.get("candidates") or []
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts).strip()

    @staticmethod
    def _call_groq_model(
        *,
        model_name: str,
        system_instruction: str,
        user_prompt: str,
    ) -> str:
        """Invoke Groq Cloud OpenAI-compatible Chat Completions API for a free-tier model."""
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = json.dumps(
            {
                "model": model_name,
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 450,
            }
        ).encode("utf-8")

        req = urllib_request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {settings.groq_api_key}",
                "User-Agent": "BookYourShow-Assistant/1.0",
            },
            method="POST",
        )
        try:
            with urllib_request.urlopen(req, timeout=12) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib_error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Groq HTTP {exc.code} ({model_name}): {detail}") from exc
        except urllib_error.URLError as exc:
            raise RuntimeError(f"Groq API request failed ({model_name}): {exc}") from exc

        choices = body.get("choices") or []
        if not choices:
            return ""
        return (choices[0].get("message", {}).get("content") or "").strip()
