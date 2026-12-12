# StagePass Chatbot System Prompt (Runtime Gemini API Integration)

This document records the exact runtime system instruction used by `backend/app/services/chat_service.py` when `GEMINI_API_KEY` (Google AI Studio Free Tier) is configured.

## Model & Endpoint
- **Provider**: Google Gemini API (Free Tier via `https://aistudio.google.com/apikey`)
- **Default Model**: `gemini-2.5-flash` (configurable via `GEMINI_MODEL`)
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
- If `GEMINI_API_KEY` is unset or an API error/quota limit occurs, `ChatService` automatically falls back to its deterministic local assistant grounded on the same live SQLite queries.
