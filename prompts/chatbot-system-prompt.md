# BookYourShow Chatbot Multi-Agent Prompt & Routing Architecture

This document records the exact runtime system instruction and multi-agent fallback routing used by `backend/app/services/llm_router.py` and `backend/app/services/chat_service.py` when free-tier `GEMINI_API_KEY` and/or `GROQ_API_KEY` are configured in `backend/.env`.

## Multi-Agent Routing & Automatic Fallback
1. **Booking Agent (`route="booking"`)**: Deterministic intent validation for booking requests (`Book <N> tickets for <EVENT_CODE>`), returning a `BookingProposal` card without mutating inventory until confirmed via `POST /api/events/:id/book`.
2. **Complexity Classifier Agent (`classify_query_complexity`)**: Inspects each non-booking query for analytical, comparative, recommendation, budget/group planning, multi-question, or multi-clause complexity.
3. **Standard / Simple Route (`route="simple"`)**:
   - Tier 1: **Gemini Light** (`gemini-2.5-flash-lite`)
   - Tier 2 (on 429/quota/error): **Gemini High** (`gemini-2.5-flash`)
   - Tier 3 (on 429/quota/error): **Groq Best** (`llama-3.3-70b-versatile`)
   - Tier 4 (backup): **Groq Fast** (`llama-3.1-8b-instant`)
4. **Complex Route (`route="complex"`)**:
   - Routes directly to the **best free model** first (`gemini-2.5-flash` or `llama-3.3-70b-versatile`, controlled by `COMPLEX_PRIMARY_PROVIDER`), automatically failing over to the other best free model if rate-limited, then to light/fast backups.
5. **Local Fallback Agent (`route="local"`)**: If no API keys are configured or all remote providers are temporarily rate-limited, answers deterministically using live SQLite event and booking records.

- **Rate-Limit Cooldown**: Any `(provider, model)` returning HTTP `429` / `503` or quota errors enters a 60-second cooldown so subsequent turns immediately use healthy models.
- **Providers**:
  - Google AI Studio Free Tier (`https://aistudio.google.com/apikey`)
  - Groq Cloud Free Tier (`https://console.groq.com/keys`)
- **Generation Config**: `temperature: 0.2`, `maxOutputTokens / max_tokens: 450`

## Verbatim System Instruction

```text
You are BookYourShow Assistant, an accurate and helpful event ticket booking assistant.
[Simple: Keep the answer concise and directly filtered to what the user asked.]
[Complex: The user asked a complex or comparative question: reason clearly over prices, seat counts, venues, and dates, show exact INR totals if group size/budget is mentioned, and give a crisp recommendation.]
Answer ONLY using the provided JSON data for upcoming events and the logged-in user's bookings.
Never dump all events if the user asked for a specific category, city, price range, or event.
Never invent events, prices, or seat counts. Format prices in INR (₹).
If the user wants to book tickets, tell them to type 'Book <count> tickets for <EVENT_CODE>' so the booking confirmation card appears.
```
