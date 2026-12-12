<div align="center">

# 🤖 AI Usage & Unedited Prompt History (`prompts/`)

**Full Transparency Log for BookYourShow — Event Ticket Booking System**

[![Unedited Gemini Session](https://img.shields.io/badge/View%20Full%20Unedited%20Chat-Google%20Gemini-4F46E5?style=for-the-badge&logo=googlegemini&logoColor=white)](https://share.gemini.google/rc9Tjx96bKDN)
[![Runtime Prompt Spec](https://img.shields.io/badge/Runtime%20AI%20Router-Prompt%20Spec-10B981?style=for-the-badge&logo=markdown&logoColor=white)](chatbot-system-prompt.md)
[![TDD Discipline](https://img.shields.io/badge/Workflow-Red--Green--Refactor-F59E0B?style=for-the-badge&logo=git&logoColor=white)](../TEST_REPORT.md)

</div>

---

## 🔗 Complete Unedited AI Pair-Programming Session

Per the Incubyte Software Craftsmanship assessment guidelines, the **entire, unedited** conversation used to architect, test, build, debug, and deploy **BookYourShow** is publicly accessible below:

> ### 🌐 Public Gemini Share Link
> **[https://share.gemini.google/rc9Tjx96bKDN](https://share.gemini.google/rc9Tjx96bKDN)**

*(No prompts or responses were edited, summarized, or removed from the linked session.)*

---

## 📂 What's Inside `prompts/`

| File / Link | Purpose | Scope |
| :--- | :--- | :--- |
| **[Public Gemini Session](https://share.gemini.google/rc9Tjx96bKDN)** | Complete, unedited end-to-end development chat | Architecture, TDD Red-Green-Refactor cycles, RBAC, Analytics, Waitlist, Multi-Agent AI, Dark Mode fixes, Deployment |
| **[`chatbot-system-prompt.md`](chatbot-system-prompt.md)** | Runtime AI system instruction & failover specification | Verbatim system prompt and complexity-routing rules used by `backend/app/services/llm_router.py` (Gemini Light → Gemini High → Groq) |

---

## 🧭 Development Milestones Captured in the Session

| Phase | Focus Area | Verification & Craftsmanship |
| :--- | :--- | :--- |
| **1. Core Platform** | FastAPI + file-backed SQLite + React 18 + Tailwind SPA | Layered architecture (`schemas` → `repositories` → `services` → `routers`) & core TDD suite |
| **2. Security & RBAC** | Hardened admin registration (`ADMIN_INVITE_SECRET` + `403` guard), JWT HS256, rate limiting, security headers | Dedicated auth & privilege-escalation unit tests |
| **3. Analytics & Ops** | Admin Dashboard charts (`GET /api/admin/stats`), Audit Logs, CSV export, SSE live seat stream | Aggregated revenue/occupancy tests & live SSE broadcasts |
| **4. Concurrency & Invariants** | Atomic `BEGIN IMMEDIATE` transactions, 8-thread race-condition stress test, 40-step randomized property-based test | Zero overselling verified across concurrent bookings & seat conservation invariants |
| **5. UX & Waitlist** | Dark-mode contrast fixes, Auth page theme toggle, FIFO Waitlist Queue & Auto-Notification bell alerts | End-to-end waitlist & notification ownership tests |
| **6. Multi-Agent AI Router** | BookYourShow Assistant with complexity classifier, `.env` auto-loader, and **Gemini Light → Gemini High → Groq** failover | 9 chatbot TDD tests covering 429 cooldown failover, complex routing, Groq-only mode, and booking safety |
| **7. Rebrand & Cloud Deploy** | Rebranded to **BookYourShow**, deployed to **Render** + **Vercel**, updated `README.md` with live URLs & screenshots | **47 / 47 tests passing (100%)** + GitHub Actions CI |

---

## 🛡️ Attribution & Integrity

- Every AI-assisted commit in the Git history is explicitly attributed with:
  ```text
  Co-authored-by: Gemini <gemini@users.noreply.github.com>
  ```
- All business rules (seat limits, past-event guards, RBAC, and atomic transactions) are enforced deterministically on the backend—never delegated to LLM output.
