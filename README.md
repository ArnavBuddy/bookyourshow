# BookYourShow — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **FastAPI**, **SQLite**, **React**, and **Tailwind CSS**, developed using strict **Test-Driven Development (Red-Green-Refactor)**, SOLID architectural principles, real-time seat updates, enterprise security middleware, and full Docker + GitHub Actions CI support.

---

## Key Features

- **JWT Authentication & Hardened RBAC**:
  - Public registration (`POST /api/auth/register`) assigns the standard `user` role by default and blocks self-escalation to `admin` with `403 Forbidden` unless a configured `ADMIN_INVITE_SECRET` is verified via constant-time comparison (`hmac.compare_digest`).
  - PBKDF2-HMAC-SHA256 salted password hashing and RFC 7519 HS256 JWT Bearer tokens.
- **Event Management, Search & Real-Time Seat Updates**:
  - Upcoming events feed ordered chronologically (`GET /api/events`) and multi-criteria search by name, venue, category, date range, and price range (`GET /api/events/search`).
  - **Live Seat Availability (SSE)**: Server-Sent Events stream (`GET /api/events/stream`) broadcasts seat changes instantaneously on bookings, cancellations, and admin seat additions without page refreshes.
  - Admin-only CRUD and seat inventory management (`POST /api/events`, `PUT /api/events/:id`, `DELETE /api/events/:id`, `POST /api/events/:id/add-seats`).
- **Concurrency-Safe Ticket Booking & Cancellation**:
  - Atomic SQLite `BEGIN IMMEDIATE` transactions prevent overselling under concurrent multi-threaded booking spikes.
  - Strict whole-number ticket validation (`StrictInt`, `>= 1` and `<= seats_available`), rejecting floats, booleans, zero, negative numbers, and excess quantities without mutating seat counts.
  - Historical `unit_price` and `total_price` snapshots preserved at booking time; owner-only pre-event cancellation (`POST /api/bookings/:id/cancel`) atomically restores seats and blocks double-cancellation.
- **Admin Analytics, Audit Logs & CSV Export**:
  - Visual Admin Dashboard (`GET /api/admin/stats`) with KPI cards, Revenue by Event bar chart, Seat Occupancy bars, Category Breakdown donut chart, and Recent Bookings feed.
  - **Admin Audit Log** (`GET /api/admin/audit-logs`) recording every `EVENT_CREATED`, `EVENT_UPDATED`, `EVENT_DELETED`, and `SEATS_ADDED` action with actor details and timestamp.
  - **CSV Export** (`GET /api/admin/export/bookings.csv`) downloading the full bookings roster as a spreadsheet-ready CSV.
- **Enterprise Security & API Documentation**:
  - Sliding-window rate limiting (`429 Too Many Requests`) on login and booking endpoints + defensive HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `X-XSS-Protection`).
  - Interactive Swagger/OpenAPI docs served at `/api/docs` (`/api/openapi.json`).
- **Polished React + Tailwind SPA**:
  - Persisted **Light / Dark Mode** toggle in the navigation bar.
  - **Printable QR E-Ticket Pass** export on confirmed bookings in **My Bookings**.
  - Live SSE seat counter badge on **Upcoming Events**, search/filter bar, interactive booking modal, and role-gated **Admin Console**.
- **DevOps Ready**:
  - One-command full-stack startup via `docker compose up --build`.
  - Automated **GitHub Actions CI** workflow (`.github/workflows/ci.yml`) running backend tests/coverage and frontend production builds on every push and PR.

---

## Architecture Overview

```text
event-ticket-booking-system/
├── .github/workflows/ci.yml   # Automated CI: backend unittest + pytest-cov & frontend Vite build
├── docker-compose.yml         # Full-stack Docker Compose (FastAPI + persistent volume + Nginx SPA)
├── backend/
│   ├── Dockerfile
│   ├── app/
│   │   ├── config.py          # Environment-driven settings (DB, JWT, RBAC secret, rate limits)
│   │   ├── database.py        # File-backed SQLite connection manager & schema (incl. audit_logs)
│   │   ├── middleware.py      # Defensive security headers & sliding-window rate limiter
│   │   ├── realtime.py        # In-process SSE pub/sub SeatBroadcaster
│   │   ├── security.py        # PBKDF2-HMAC-SHA256 hashing & HS256 JWT helpers
│   │   ├── dependencies.py    # FastAPI Depends: DB, JWT auth, require_admin
│   │   ├── schemas/           # Pydantic v2 DTOs (auth, event, booking, analytics, audit logs)
│   │   ├── repositories/      # Parameterized SQLite persistence & atomic transactions
│   │   ├── services/          # Business-rule enforcement (Auth, Event, Booking, Analytics)
│   │   └── routers/           # REST API handlers (/api/auth, /api/events, /api/bookings, /api/admin)
│   ├── tests/                 # 47 TDD unit, integration, concurrency & property-based tests
│   ├── seed.py                # Idempotent demo data seeder (accounts, events, sample bookings)
│   └── requirements.txt
├── frontend/                  # Vite + React 18 + Tailwind CSS 3 SPA (Dark Mode + SSE + QR Pass)
│   ├── Dockerfile
│   ├── nginx.conf             # Reverse proxy for /api/* with SSE buffering disabled
│   ├── src/api/client.js      # Fetch client with JWT Bearer header, SSE URL, and CSV download
│   ├── src/context/           # AuthContext with session persistence
│   ├── src/components/        # Navbar, AdminAnalytics, SearchFilterBar, EventCard, Modals
│   └── src/pages/             # AuthPage, EventsPage, MyBookingsPage, AdminPage
├── docs/screenshots/          # Application screenshots
├── prompts/                   # Unedited AI chat history folder
├── TEST_REPORT.md             # Complete 47/47 test execution report
└── README.md
```

---

## Application Screenshots

### 1. Upcoming Events Dashboard & Search Filters
![Upcoming Events Dashboard](docs/screenshots/01-dashboard.png)

### 2. My Bookings & Pre-Event Cancellation
![My Bookings Page](docs/screenshots/02-my-bookings.png)

### 3. Admin Event Console
![Admin Event Console](docs/screenshots/03-admin-console.png)

---

## Local Setup & Running Instructions

### Option A: One-Command Docker Compose

```bash
docker compose up --build
```

- **Frontend SPA:** `http://localhost:3000`
- **Backend API & Swagger Docs:** `http://localhost:8000/api/docs`

### Option B: Manual Local Setup

#### Prerequisites
- **Python 3.11+**
- **Node.js 18+** and **npm 9+**

#### 1. Backend Setup (FastAPI + SQLite)

```bash
cd backend
python3 -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (Git Bash):
# source .venv/Scripts/activate

pip install -r requirements.txt

# Seed demo admin/user accounts, 6 upcoming events, and sample bookings
python3 seed.py

# Start the FastAPI server on http://127.0.0.1:8000
uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI/Swagger documentation is available at `http://127.0.0.1:8000/api/docs`.

**Seeded Demo Accounts** (after running `python3 seed.py`):
- **Admin:** `admin@eventbook.com` / `Admin@123`
- **Attendee:** `user@eventbook.com` / `User@123`

#### Optional: Enable Multi-Agent Free-Tier AI Router (Gemini + Groq)

The floating **BookYourShow Assistant** uses a multi-agent fallback router grounded on live SQLite data:
- **Simple queries**: Gemini Light (`gemini-2.5-flash-lite`) → Gemini High (`gemini-2.5-flash`) → Groq (`llama-3.3-70b-versatile`) → Local Engine.
- **Complex queries** (comparisons, group budgets, recommendations): Routes directly to the best free model (`gemini-2.5-flash` ↔ `llama-3.3-70b-versatile`) with automatic rate-limit failover.

1. Generate free API keys at [Google AI Studio](https://aistudio.google.com/apikey) and/or [Groq Console](https://console.groq.com/keys).
2. Create `backend/.env` from `backend/.env.example` (loaded automatically on startup) and restart `uvicorn`:

```bash
GEMINI_API_KEY=your-free-gemini-api-key
GROQ_API_KEY=your-free-groq-api-key
GEMINI_LIGHT_MODEL=gemini-2.5-flash-lite
GEMINI_HIGH_MODEL=gemini-2.5-flash
GROQ_BEST_MODEL=llama-3.3-70b-versatile
COMPLEX_PRIMARY_PROVIDER=gemini
```

All ticket bookings proposed by the chatbot are strictly executed through `POST /api/events/:id/book` after explicit user confirmation. See [prompts/chatbot-system-prompt.md](prompts/chatbot-system-prompt.md) for the exact runtime system prompt.

#### 2. Frontend Setup (React + Vite + Tailwind CSS)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies all `/api/*` requests directly to `http://127.0.0.1:8000`.

#### 3. Running the Test Suite

```bash
cd backend
# Run with standard unittest (zero extra test dependencies)
python3 -m unittest discover -s tests -v

# Or run with pytest and coverage report
pytest --cov=app --cov-report=term-missing
```

See [TEST_REPORT.md](TEST_REPORT.md) for the complete 47/47 passing test output.

---

## REST API Reference

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a standard `user` account (admin creation restricted to `seed.py` or `ADMIN_INVITE_SECRET`) |
| `POST` | `/api/auth/login` | Public | Authenticate credentials and receive a JWT (rate-limited) |
| `GET` | `/api/auth/me` | Authenticated | Return the currently authenticated user's profile |
| `GET` | `/api/events/stream` | Public SSE | Real-time Server-Sent Events stream of seat availability updates |
| `POST` | `/api/events` | Admin only | Create a new event (enforces unique `event_code`, records audit log) |
| `GET` | `/api/events` | Authenticated | List all upcoming events ordered by `date_time` |
| `GET` | `/api/events/search` | Authenticated | Filter events by `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price` |
| `PUT` | `/api/events/:id` | Admin only | Update an event's details (rejects duplicate `event_code`, records audit log) |
| `DELETE` | `/api/events/:id` | Admin only | Delete an event (records audit log) |
| `POST` | `/api/events/:id/book` | Authenticated | Book tickets (`{ "tickets": N }`) atomically, snapshot total price, broadcast SSE (rate-limited) |
| `POST` | `/api/events/:id/add-seats` | Admin only | Add seats (`{ "seats": N }`) to an event, record audit log, broadcast SSE |
| `GET` | `/api/bookings/me` | Authenticated | View the logged-in user's booking history |
| `POST` | `/api/bookings/:id/cancel` | Booking owner | Cancel a confirmed booking before the event starts, restore seats, broadcast SSE |
| `GET` | `/api/admin/stats` | Admin only | Aggregated revenue, seat occupancy, category breakdown, and recent booking activity |
| `GET` | `/api/admin/audit-logs` | Admin only | Recent timestamped administrative activity trail |
| `GET` | `/api/admin/export/bookings.csv` | Admin only | Downloadable CSV export of the full bookings roster |
| `POST` | `/api/events/:id/waitlist` | Authenticated | Join the FIFO waitlist for a sold-out upcoming event |
| `DELETE` | `/api/events/:id/waitlist` | Authenticated | Leave an active event waitlist |
| `GET` | `/api/waitlist/me` | Authenticated | View the logged-in user's waitlist entries and queue positions |
| `GET` | `/api/notifications/me` | Authenticated | View unread and read seat-availability notifications |
| `POST` | `/api/notifications/:id/read` | Owner | Mark a notification as read |
| `POST` | `/api/chat` | Authenticated | Multi-Agent AI Assistant (Gemini Light → Gemini High → Groq + complex best-model routing + local fallback) |
| `GET` | `/api/docs` | Public | Interactive Swagger / OpenAPI 3.1 API explorer |

---

## My AI Usage

### AI Tools Used
- **Google Gemini**: Primary AI pair-programming assistant used throughout architecture design, Test-Driven Development (TDD), backend/frontend implementation, DevOps configuration, and documentation.

### How I Used AI
1. **Requirements Decomposition & Layered Architecture**: Used Gemini to map every endpoint, database constraint, and business rule from the assessment specification into a clean layered FastAPI architecture (`schemas` → `repositories` → `services` → `routers`) backed by file-based SQLite.
2. **Strict Red-Green-Refactor TDD**: Authored failing tests first for every vertical slice—including core auth/events/bookings, hardened admin RBAC, admin analytics, audit logs, CSV export, rate limiting, security headers, multi-threaded race conditions, and randomized property-based seat conservation invariants—before writing implementation code and refactoring.
3. **Frontend & DevOps Acceleration**: Used Gemini to scaffold the responsive React 18 + Tailwind CSS 3 interface (charts, Dark Mode, SSE live seat updates, printable QR ticket passes, CSV export, and audit log viewer), plus Docker Compose and GitHub Actions CI workflows.
4. **Commit Attribution**: Every AI-assisted commit is explicitly tagged with `Co-authored-by: Gemini <gemini@users.noreply.github.com>`.

### Reflection on AI Impact (Where AI Helped & Where TDD Caught Mistakes)
- **Where AI accelerated delivery**: AI dramatically reduced boilerplate time for Pydantic schemas, SQL aggregations, React modals, and Nginx/Docker/CI configs, freeing time to focus on domain invariants, concurrency safety, and security hardening.
- **Where AI fell short**:
  1. *Method-name assumption drift*: When wiring SSE seat broadcasts into the routers after adding new modules, AI initially invoked `EventRepository(db).get_by_id(event_id)` instead of the repository's actual `find_by_id(event_id)` method.
  2. *Initial public role flexibility*: The first auth draft allowed passing `"role": "admin"` directly to `/api/auth/register` for convenience—a real-world privilege escalation flaw that needed explicit RBAC hardening via `ADMIN_INVITE_SECRET` and seeded accounts.
  3. *CSS version mismatch*: Early UI prototypes occasionally leaned on Tailwind v4 utility names even though the project targets Tailwind v3.
- **How TDD prevented regressions**: Running the 34-test suite immediately after every change caught the `EventRepository.get_by_id` mismatch in seconds before it could ever be committed, verified that 8 concurrent booking threads never oversell a 5-seat event, and proved across 40 randomized book/cancel/add-seat operations that `initial_seats + added_seats - confirmed_tickets == seats_available` holds without exception.
