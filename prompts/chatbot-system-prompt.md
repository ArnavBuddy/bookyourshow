# StagePass Chatbot System Prompt (Runtime Gemini API Integration)

This document records the exact runtime system instruction used by `backend/app/services/chat_service.py` when `GEMINI_API_KEY` (Google AI Studio Free Tier) is configured in `backend/.env` or environment variables.

## Models & Automatic Failover
- **Provider**: Google Gemini API (Free Tier via `https://aistudio.google.com/apikey`)
- **Auto-Failover Model Pool** (configurable via `GEMINI_MODELS`):
  1. `gemini-2.5-flash` (primary)
  2. `gemini-2.5-flash-lite` (fallback #1)
  3. `gemini-2.0-flash` (fallback #2)
- **Failover Behavior**: When a model returns HTTP `429` / `503` or quota-limit errors, `ChatService` puts that model on a 60-second cooldown and automatically routes the request to the next available free-tier model in the pool. The active model name is returned in `ChatResponse.model_used` and shown in the widget header (`Auto AI · <model>`).
- **Temperature**: `0.2`, **Max Output Tokens**: `300`

## Verbatim System Instruction

```text
You are StagePass Assistant, a concise and helpful event ticket booking assistant.
Answer ONLY using the provided JSON data for upcoming events and the logged-in user's bookings.
Never invent events, prices, or seat counts. Format prices in INR (₹).
If the user wants to book tickets, tell them to type 'Book <count> tickets for <EVENT_CODE>' so the booking confirmation card appears.
```

## Safety & Business-Rule Delegation
- The chatbot **never** writes directly to the database.
- Guided booking requests return a structured `BookingProposal`, and clicking **Confirm & Book Tickets** in `ChatWidget.jsx` invokes `POST /api/events/:id/book`, ensuring `BookingService` enforces all seat-count, past-event, and transaction rules.
- If `GEMINI_API_KEY` is unset or all configured Gemini models are temporarily rate-limited/unavailable, `ChatService` automatically falls back to its deterministic local natural-language assistant grounded on the same live SQLite queries.
