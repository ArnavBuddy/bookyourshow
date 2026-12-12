<div align="center">

# 🎟️ BookYourShow — AI-Powered Event Ticket Booking Platform

**Concurrency-Safe Full-Stack Ticketing · Real-Time SSE Seats · FIFO Waitlist Auto-Alerts · Multi-Agent Gemini + Groq AI Assistant**

[![Live Frontend](https://img.shields.io/badge/Live%20App-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://bookyourshow-seven.vercel.app/)
[![Swagger API](https://img.shields.io/badge/Swagger%20API%20Docs-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://bookyourshow-api-1qpy.onrender.com/api/docs)
[![TDD Tests](https://img.shields.io/badge/TDD%20Tests-47%2F47%20Passing-16A34A?style=for-the-badge&logo=pytest&logoColor=white)](TEST_REPORT.md)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React%2018-Tailwind%20CSS-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Multi-Agent AI](https://img.shields.io/badge/AI%20Router-Gemini%20%2B%20Groq-4F46E5?style=for-the-badge&logo=googlegemini&logoColor=white)](prompts/chatbot-system-prompt.md)

[🚀 Launch Live App](https://bookyourshow-seven.vercel.app/) · [📖 Interactive Swagger Docs](https://bookyourshow-api-1qpy.onrender.com/api/docs) · [🧪 47/47 TDD Test Report](TEST_REPORT.md) · [🤖 AI Router Prompt Spec](prompts/chatbot-system-prompt.md)

</div>

---

## 🌐 Live Deployment & Demo Credentials

| Service | Live URL | Notes |
| :--- | :--- | :--- |
| **Frontend Web App (Vercel)** | [https://bookyourshow-seven.vercel.app/](https://bookyourshow-seven.vercel.app/) | React 18 + Vite + Tailwind CSS (Light & Dark Mode) |
| **Backend API & Swagger Docs (Render)** | [https://bookyourshow-api-1qpy.onrender.com/api/docs](https://bookyourshow-api-1qpy.onrender.com/api/docs) | FastAPI + SQLite + SSE (`GET /api/health` for status) |

> **Free-Tier Wake-Up Note:** The backend runs on Render's free tier; if idle for 15+ minutes, the very first request may take ~30–60 seconds to wake up.

### 🔑 Pre-Seeded Demo Accounts

| Role | Email | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Attendee (User)** | `user@eventbook.com` | `User@123` | Browse/search events, live seat booking, QR E-Tickets, waitlist, AI Assistant |
| **Administrator** | `admin@eventbook.com` | `Admin@123` | Full Admin Console, Analytics charts, Event CRUD, `+Seats`, Audit Logs, CSV Export |

*(One-click **Demo Attendee** and **Demo Admin** quick-fill buttons are also available on the sign-in screen.)*

---

## ✨ Why BookYourShow Stands Out

- **🤖 Multi-Agent AI Assistant (Gemini + Groq + Local Engine):** Complexity-aware router that sends simple queries to **Gemini Light** (`gemini-2.5-flash-lite`) → **Gemini High** (`gemini-2.5-flash`) → **Groq** (`llama-3.3-70b-versatile`) with 60-second rate-limit cooldowns, routes complex comparisons straight to the **best free model**, and delegates all ticket bookings through deterministic backend validation.
- **🔒 Zero-Oversell Concurrency & Hardened RBAC:** Atomic SQLite `BEGIN IMMEDIATE` transactions verified under 8-thread race-condition stress tests and 40-step randomized property-based seat conservation invariants. Public `/api/auth/register` blocks `admin` self-escalation (`403 Forbidden`) unless `ADMIN_INVITE_SECRET` is verified via constant-time `hmac.compare_digest`.
- **⚡ Real-Time Seat Updates (SSE):** Server-Sent Events (`GET /api/events/stream`) push live seat counts to all connected browsers instantaneously on bookings, cancellations, and admin seat releases.
- **🔔 FIFO Waitlist & Instant Auto-Notifications:** When an event sells out, users join a FIFO queue (`Waitlist #1`) and receive automatic unread alerts in the navbar bell dropdown the moment a cancellation or admin `+Seats` action opens inventory.
- **📊 Executive Admin Analytics & Auditability:** Live KPI cards, Revenue by Event bars, Seat Occupancy ratios, Category Breakdown donut chart, Recent Booking Activity feed, Admin Audit Logs, and one-click `bookyourshow-bookings.csv` export.
- **🎫 Printable QR E-Ticket Passes & Dark/Light Mode:** Instant downloadable/printable QR ticket passes on confirmed bookings and a persisted dark/light theme across every page.

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (Vercel · React 18 + Vite + Tailwind)"]
        UI["Pages: Auth · Events · My Bookings · Admin Console"]
        ChatUI["Floating BookYourShow Assistant Widget"]
        SSEClient["EventSource Live Seat Subscriber"]
    end

    subgraph API["FastAPI Backend (Render · Python 3.11)"]
        MW["Security Headers & Sliding-Window Rate Limiter"]
        Auth["JWT HS256 Auth & Hardened RBAC Guard"]
        Routers["REST Routers: /auth · /events · /bookings · /waitlist · /chat · /admin"]
        Services["Domain Services: Auth · Event · Booking · Waitlist · Analytics · Chat"]
        RouterAgent["Multi-Agent LLM Router (llm_router.py)"]
        Broadcaster["In-Process SSE Seat Broadcaster"]
        Repos["Parameterized Repositories (Atomic BEGIN IMMEDIATE)"]
    end

    subgraph Data["Persistence & External AI Providers"]
        DB[("File-Backed SQLite DB\nusers · events · bookings\nwaitlist · notifications · audit_logs")]
        Gemini["Google Gemini Free Tier\n2.5-flash-lite & 2.5-flash"]
        Groq["Groq Cloud Free Tier\nllama-3.3-70b-versatile & 3.1-8b-instant"]
    end

    UI -->|HTTPS JSON + Bearer JWT| MW
    ChatUI -->|POST /api/chat| MW
    SSEClient -.->|GET /api/events/stream| Broadcaster
    MW --> Auth --> Routers --> Services
    Services --> Repos --> DB
    Services --> Broadcaster
    Services --> RouterAgent
    RouterAgent -->|Auto-Failover| Gemini
    RouterAgent -->|Auto-Failover| Groq
```

---

## 🧠 Multi-Agent AI Fallback Flowchart

Every user message sent to `POST /api/chat` is grounded strictly on live SQLite events and the logged-in user's isolated bookings, then routed through the multi-agent pipeline below:

```mermaid
flowchart TD
    Start(["User Message → POST /api/chat"]) --> Fetch["Fetch Live Upcoming Events & User's Bookings from SQLite"]
    Fetch --> BookingCheck{"Booking Intent?\n(book / buy / reserve)"}

    BookingCheck -- "Yes" --> BookingAgent["Booking Validation Agent\n(route = 'booking')"]
    BookingAgent --> Proposal["Return Structured BookingProposal Card\n(Mutates DB ONLY after Confirm → POST /api/events/:id/book)"]

    BookingCheck -- "No" --> Classifier["Complexity Classifier Agent\n(compare · budget · group · recommend · multi-clause)"]
    Classifier --> Complexity{"Query Complexity?"}

    Complexity -- "Simple Query\n(route = 'simple')" --> S1["1. Gemini Light\n(gemini-2.5-flash-lite)"]
    S1 -- "429 / Quota / Error\n(60s Cooldown)" --> S2["2. Gemini High\n(gemini-2.5-flash)"]
    S2 -- "429 / Quota / Error\n(60s Cooldown)" --> S3["3. Groq Best\n(llama-3.3-70b-versatile)"]
    S3 -- "429 / Quota / Error\n(60s Cooldown)" --> S4["4. Groq Fast\n(llama-3.1-8b-instant)"]

    Complexity -- "Complex Query\n(route = 'complex')" --> C1["1. Best Free Primary\n(gemini-2.5-flash or llama-3.3-70b-versatile)"]
    C1 -- "429 / Quota / Error\n(60s Cooldown)" --> C2["2. Best Free Secondary\n(Cross-Provider Failover)"]
    C2 -- "429 / Quota / Error\n(60s Cooldown)" --> C3["3. Light / Fast Backups\n(flash-lite → 8b-instant)"]

    S1 -- "Success" --> Done(["Return ChatResponse\nwith provider, model_used, route & fallback_used"])
    S2 -- "Success" --> Done
    S3 -- "Success" --> Done
    S4 -- "Success" --> Done
    C1 -- "Success" --> Done
    C2 -- "Success" --> Done
    C3 -- "Success" --> Done

    S4 -- "All Remote Models Unavailable" --> Local["Deterministic Local NLP Engine\n(route = 'local' · Category, City, Price & Booking Filters)"]
    C3 -- "All Remote Models Unavailable" --> Local
    Local --> Done
```

---

## 📸 Visual Walkthrough (Live Production Screenshots)

### 1. 🤖 BookYourShow AI Assistant — Enquiries, Guided Booking & Comparisons

Natural-language filtering, in-chat confirmed ticket reservations (updating live seat counts from **77 → 75** instantly), isolated booking history lookups, and multi-constraint budget comparisons:

| Live Category Enquiry (`list ongoing conferences`) | Guided In-Chat Booking & Live Seat Update |
| :---: | :---: |
| ![Chatbot Event Enquiry](docs/screenshots/01-chatbot-enquiry.png) | ![Chatbot Guided Booking](docs/screenshots/02-chatbot-guided-booking.png) |

| Isolated User Booking History (`Show my bookings`) | Budget & Group Comparison (`under 2500 for 3 friends`) |
| :---: | :---: |
| ![Chatbot My Bookings](docs/screenshots/03-chatbot-my-bookings.png) | ![Chatbot Budget Comparison](docs/screenshots/04-chatbot-complex-query.png) |

---

### 2. 📊 Admin Event Console — Real-Time Data Visuals & Inventory Ops

Protected by strict Admin RBAC (`GET /api/admin/stats`), visualizing confirmed revenue, seat occupancy, category distribution, recent booking activity, audit logs, and one-click CSV export:

#### KPI Cards, Sales & Revenue by Event, and Seat Occupancy Charts
![Admin KPI and Revenue Charts](docs/screenshots/05-admin-kpi-revenue.png)

#### Category Breakdown Donut Chart, Recent Booking Activity & Event Inventory Table
![Admin Category Breakdown and Inventory](docs/screenshots/06-admin-category-activity.png)

---

### 3. 🔔 Sold-Out Waitlist Queue & Instant Auto-Notifications

When an event hits `0` seats (`Midnight Jazz & Blues Collective`), attendees join a FIFO waitlist (`Queue #1`) and receive an automatic alert in the navbar bell dropdown the instant seats open up:

| Sold-Out Event Card (`Waitlist #1 · Leave`) | Instant Auto-Alert on Seat Release (`Book Now`) |
| :---: | :---: |
| ![Waitlist Event Card](docs/screenshots/07-waitlist-card.png) | ![Waitlist Auto Notification](docs/screenshots/09-waitlist-notification.png) |

#### Dedicated `My Waitlist` Tracker in My Bookings
![My Waitlist Queue](docs/screenshots/08-waitlist-queue.png)

---

## 🛠️ Local Setup & Running Instructions

### Option A: One-Command Docker Compose

```bash
docker compose up --build
```
- **Frontend SPA:** `http://localhost:3000`
- **Backend API & Swagger Docs:** `http://localhost:8000/api/docs`

### Option B: Manual Local Setup

#### 1. Backend (FastAPI + SQLite)
```bash
cd backend
python3 -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (Git Bash):
# source .venv/Scripts/activate

pip install -r requirements.txt
cp .env.example .env   # Add your free GEMINI_API_KEY and/or GROQ_API_KEY
python3 seed.py
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend (React + Vite + Tailwind CSS)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies all `/api/*` calls to `http://127.0.0.1:8000`.

#### 3. Run the Full 47-Test TDD Suite
```bash
cd backend
python3 -m unittest discover -s tests -v
# Or with pytest & coverage:
pytest --cov=app --cov-report=term-missing
```
See [TEST_REPORT.md](TEST_REPORT.md) for the complete **47 / 47 PASSED (100%)** breakdown.

---

## 📡 REST API Reference

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a standard `user` account (`admin` blocked unless `ADMIN_INVITE_SECRET` matches) |
| `POST` | `/api/auth/login` | Public | Authenticate credentials and issue HS256 JWT (rate-limited) |
| `GET` | `/api/auth/me` | Authenticated | Return current user profile |
| `GET` | `/api/events/stream` | Public SSE | Real-time Server-Sent Events stream of seat availability updates |
| `POST` | `/api/events` | Admin only | Create event (unique `event_code`, audit logged) |
| `GET` | `/api/events` | Authenticated | List upcoming events ordered chronologically |
| `GET` | `/api/events/search` | Authenticated | Filter by `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price` |
| `PUT` | `/api/events/:id` | Admin only | Update event details (duplicate `event_code` guard, audit logged) |
| `DELETE` | `/api/events/:id` | Admin only | Delete event (audit logged) |
| `POST` | `/api/events/:id/book` | Authenticated | Atomic ticket booking, price snapshot, SSE broadcast (rate-limited) |
| `POST` | `/api/events/:id/add-seats` | Admin only | Add seats, auto-notify waitlisted users, audit log, SSE broadcast |
| `GET` | `/api/bookings/me` | Authenticated | View logged-in user's booking history |
| `POST` | `/api/bookings/:id/cancel` | Owner | Cancel confirmed pre-event booking, restore seats, auto-notify waitlist, SSE broadcast |
| `POST` | `/api/events/:id/waitlist` | Authenticated | Join FIFO waitlist for a sold-out upcoming event |
| `DELETE` | `/api/events/:id/waitlist` | Authenticated | Leave an active waitlist |
| `GET` | `/api/waitlist/me` | Authenticated | View user's waitlist entries and queue positions |
| `GET` | `/api/notifications/me` | Authenticated | View unread and read seat-availability alerts |
| `POST` | `/api/notifications/:id/read` | Owner | Mark a waitlist notification as read |
| `POST` | `/api/chat` | Authenticated | Multi-Agent AI Assistant (Gemini Light → Gemini High → Groq + Complex Best-Model Router) |
| `GET` | `/api/admin/stats` | Admin only | Aggregated revenue, occupancy, category breakdown, and recent activity |
| `GET` | `/api/admin/audit-logs` | Admin only | Timestamped admin activity trail |
| `GET` | `/api/admin/export/bookings.csv` | Admin only | Downloadable CSV export (`bookyourshow-bookings.csv`) |
| `GET` | `/api/health` | Public | Liveness health check (`{"status": "ok"}`) |
| `GET` | `/api/docs` | Public | Interactive Swagger / OpenAPI 3.1 explorer |

---

## 🧭 My AI Usage

### AI Tools Used
- **Google Gemini (Pair Programming & Runtime AI):** Used throughout architecture design, strict Red-Green-Refactor TDD, frontend/backend implementation, DevOps configuration, and as the primary free-tier LLM provider inside the BookYourShow Assistant.
- **Groq Cloud (Runtime AI Failover):** Integrated as the secondary free-tier provider (`llama-3.3-70b-versatile` & `llama-3.1-8b-instant`) inside the multi-agent fallback router.

### How AI Accelerated Engineering & How TDD Caught Mistakes
1. **Strict Red-Green-Refactor Discipline:** Every vertical slice—Auth/RBAC, Events, Atomic Bookings, Admin Analytics, Waitlist Auto-Notifications, Concurrency/Property Invariants, and the Multi-Agent Gemini + Groq Router—was written test-first with failing Red commits before Green implementation commits, all tagged with `Co-authored-by: Gemini <gemini@users.noreply.github.com>`.
2. **Real Mistakes Caught by TDD & Code Review:**
   - *Method-name drift:* During SSE integration, AI initially called `EventRepository.get_by_id` instead of `find_by_id`—caught immediately by the automated test suite before commit.
   - *Privilege escalation hardening:* Early registration scaffolding accepted a `role` field directly; hardened to enforce `403 Forbidden` on public admin signup unless `ADMIN_INVITE_SECRET` verifies.
   - *`.env` auto-loading gap:* Initial chatbot config relied solely on shell exports, ignoring local `backend/.env` files—fixed with a zero-dependency `.env` loader verified by unit tests.
   - *Dark-mode input contrast:* Fixed low-contrast form text in dark mode across every modal and filter bar.
3. **Full Transparency:** Unedited prompt logs are stored in [`prompts/`](prompts/), and the exact runtime multi-agent prompt & routing spec is documented in [`prompts/chatbot-system-prompt.md`](prompts/chatbot-system-prompt.md).
