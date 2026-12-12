# StagePass — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **FastAPI**, **SQLite**, **React**, and **Tailwind CSS**, developed using strict **Test-Driven Development (Red-Green-Refactor)** and SOLID architectural principles.

---

## Key Features

- **JWT Authentication & RBAC**: User registration and login (`POST /api/auth/register`, `POST /api/auth/login`) using PBKDF2-HMAC-SHA256 salted password hashing and RFC 7519 HS256 JWT Bearer tokens, with role-based guards (`user` vs `admin`).
- **Event Management & Search**:
  - Upcoming events feed ordered chronologically (`GET /api/events`).
  - Multi-criteria search by event name, venue, category, date range, and price range (`GET /api/events/search`).
  - Admin-only creation, updates, deletion, and seat additions (`POST /api/events`, `PUT /api/events/:id`, `DELETE /api/events/:id`, `POST /api/events/:id/add-seats`).
- **Transactional Ticket Booking & Cancellation**:
  - Atomic SQLite `BEGIN IMMEDIATE` transactions prevent seat overselling.
  - Strict whole-number ticket validation (`>= 1` and `<= seats_available`), rejecting floats, booleans, zero, negative numbers, and excess quantities without mutating seat counts.
  - Past events cannot be booked; bookings snapshot `unit_price` and `total_price` at booking time so later event price updates never corrupt historical records.
  - Owner-only pre-event cancellation (`POST /api/bookings/:id/cancel`) marks bookings `cancelled`, atomically restores seats, and blocks double-cancellation.
- **Responsive React + Tailwind SPA**:
  - Clean authentication flow with quick-fill demo accounts.
  - Searchable/filterable Upcoming Events dashboard with disabled states for Sold Out or Started events.
  - Interactive ticket booking modal with live total calculation.
  - **My Bookings** page showing confirmed/cancelled bookings and pre-event Cancel controls.
  - **Admin Console** with KPI metrics, event CRUD modals, and quick seat-release controls.

---

## Architecture Overview

```text
event-ticket-booking-system/
├── backend/
│   ├── app/
│   │   ├── config.py          # Environment-driven settings
│   │   ├── database.py        # File-backed SQLite connection manager & schema
│   │   ├── security.py        # PBKDF2-HMAC-SHA256 hashing & HS256 JWT helpers
│   │   ├── dependencies.py    # FastAPI Depends: DB, JWT auth, require_admin
│   │   ├── schemas/           # Pydantic v2 request/response DTOs & EventSearchFilter
│   │   ├── repositories/      # Parameterized SQLite persistence & atomic transactions
│   │   ├── services/          # Business-rule enforcement (Auth, Event, Booking)
│   │   └── routers/           # REST API route handlers (/api/auth, /api/events, /api/bookings)
│   ├── tests/                 # 28 TDD unit & API integration tests (file-backed SQLite)
│   ├── seed.py                # Idempotent demo data seeder
│   └── requirements.txt
├── frontend/                  # Vite + React 18 + Tailwind CSS 3 SPA
│   ├── src/api/client.js      # Fetch client with automatic JWT Bearer header
│   ├── src/context/           # AuthContext with session persistence
│   ├── src/components/        # Navbar, SearchFilterBar, EventCard, Modals
│   └── src/pages/             # AuthPage, EventsPage, MyBookingsPage, AdminPage
├── docs/screenshots/          # Application screenshots
├── prompts/                   # Unedited AI chat history folder
├── TEST_REPORT.md             # Full test execution report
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

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** and **npm 9+**

### 1. Backend Setup (FastAPI + SQLite)

```bash
cd backend
python3 -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (Git Bash):
# source .venv/Scripts/activate

pip install -r requirements.txt

# (Optional) Seed demo admin/user accounts and 6 sample upcoming events
python3 seed.py

# Start the FastAPI server on http://127.0.0.1:8000
uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI/Swagger documentation is available at `http://127.0.0.1:8000/docs`.

**Seeded Demo Accounts** (after running `python3 seed.py`):
- **Admin:** `admin@eventbook.com` / `Admin@123`
- **Attendee:** `user@eventbook.com` / `User@123`

### 2. Frontend Setup (React + Vite + Tailwind CSS)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies all `/api/*` requests directly to `http://127.0.0.1:8000`.

### 3. Running the Test Suite

```bash
cd backend
# Run with standard unittest (zero extra test dependencies)
python3 -m unittest discover -s tests -v

# Or run with pytest and coverage report
pytest --cov=app --cov-report=term-missing
```

See [TEST_REPORT.md](TEST_REPORT.md) for the complete 28/28 passing test output.

---

## REST API Reference

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a standard `user` account (admin creation restricted to `seed.py` or `ADMIN_INVITE_SECRET`) |
| `POST` | `/api/auth/login` | Public | Authenticate credentials and receive a JWT |
| `GET` | `/api/auth/me` | Authenticated | Return the currently authenticated user's profile |
| `POST` | `/api/events` | Admin only | Create a new event (enforces unique `event_code`) |
| `GET` | `/api/events` | Authenticated | List all upcoming events ordered by `date_time` |
| `GET` | `/api/events/search` | Authenticated | Filter events by `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price` |
| `PUT` | `/api/events/:id` | Admin only | Update an event's details (rejects duplicate `event_code`) |
| `DELETE` | `/api/events/:id` | Admin only | Delete an event |
| `POST` | `/api/events/:id/book` | Authenticated | Book tickets (`{ "tickets": N }`) atomically and snapshot total price |
| `POST` | `/api/events/:id/add-seats` | Admin only | Add seats (`{ "seats": N }`) to an event |
| `GET` | `/api/bookings/me` | Authenticated | View the logged-in user's booking history |
| `POST` | `/api/bookings/:id/cancel` | Booking owner | Cancel a confirmed booking before the event starts and restore seats |
| `GET` | `/api/admin/stats` | Admin only | Aggregated revenue, seat occupancy, category breakdown, and recent booking activity |

---

## My AI Usage

### AI Tools Used
- **Google Gemini**: Primary AI pair-programming assistant used throughout architecture design, Test-Driven Development (TDD), backend/frontend implementation, and documentation.

### How I Used AI
1. **Requirements Decomposition & Architecture**: Used Gemini to map every endpoint, database constraint, and business rule from the assessment specification into a clean layered FastAPI architecture (`schemas` → `repositories` → `services` → `routers`) backed by file-based SQLite.
2. **Test-Driven Development (Red-Green-Refactor)**: Used Gemini to author failing test suites first for each vertical slice (`auth`, `events`, `bookings`), verify failing assertions, implement minimal passing code, and then refactor (such as extracting `_build_auth_response` in `AuthService` and introducing the immutable `EventSearchFilter` value object).
3. **Concurrency & Edge-Case Hardening**: Worked with Gemini to use SQLite `BEGIN IMMEDIATE` atomic updates for booking and cancellation seat mutations, Pydantic `StrictInt` to reject booleans/floats in ticket counts, UTC ISO normalization for reliable date-range filtering, and historical price snapshotting.
4. **Frontend SPA Scaffolding**: Used Gemini to build the responsive React 18 + Tailwind CSS 3 interface, including role-gated Admin Console views, search/filter controls, and disabled booking states for sold-out or already-started events.
5. **Documentation & Verification**: Used Gemini to generate the test execution report, API documentation, and UI preview screenshots, with every AI-assisted commit transparently tagged via `Co-authored-by: Gemini <gemini@users.noreply.github.com>`.

### Reflection on AI Impact
Using Gemini accelerated boilerplate creation (schemas, React modals, and repetitive CRUD wiring) while letting me focus my review energy on domain invariants—such as preventing double-cancellation, preserving booking price snapshots after event price edits, and ensuring atomic seat updates. Enforcing Red-Green-Refactor commits kept AI-generated code tightly verifiable at every step, and visually inspecting rendered UI previews caught subtle layout issues (such as Tailwind v3 utility compatibility and card spacing) before final delivery.
