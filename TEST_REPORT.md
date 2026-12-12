# Test Execution Report — Event Ticket Booking System

**Date:** 2026-12-12  
**Runner:** `python3 -m unittest discover -s tests -v` (also compatible with `pytest -v`)  
**Database Mode:** Isolated file-backed SQLite database per test (`tempfile.TemporaryDirectory`)  
**Overall Result:** **34 / 34 PASSED (100%)**

## Summary by Test Module

| Module | Test Cases | Passed | Failed | Focus Areas |
| :--- | :---: | :---: | :---: | :--- |
| `tests/test_auth.py` | 10 | 10 | 0 | Standard user registration, blocking public admin self-escalation (403), `ADMIN_INVITE_SECRET` verification, duplicate email (case-insensitive), validation, login, JWT expiry/tampering, non-in-memory DB enforcement |
| `tests/test_events.py` | 7 | 7 | 0 | Auth guard, admin-only RBAC (POST/PUT/DELETE), upcoming-only listing, unique `event_code` on create/update, multi-criteria search filters, invalid ranges |
| `tests/test_bookings.py` | 8 | 8 | 0 | Atomic seat deduction, price snapshot preservation, invalid ticket counts (`0`, `-3`, `1.5`, `True`, `"two"`, `> seats`), past-event guard, admin `add-seats`, user booking isolation, owner-only/pre-start/idempotent cancellation, exact seat exhaustion, 404 guards |
| `tests/test_admin_stats.py` | 3 | 3 | 0 | Admin-only RBAC on `GET /api/admin/stats`, empty-DB zero-division safety, revenue/occupancy/category aggregation, exclusion of cancelled bookings from sales metrics, recent booking feed |
| `tests/test_enterprise_features.py` | 6 | 6 | 0 | Swagger docs at `/api/docs`, defensive HTTP security headers, Admin Audit Log trail + RBAC, Admin CSV booking export + RBAC, sliding-window rate limiting (429), 8-thread concurrent booking race-condition safety, 40-step randomized property-based seat conservation invariant |
| **Total** | **34** | **34** | **0** | **All core requirements, RBAC hardening, analytics, enterprise security, concurrency, and invariants verified** |

## Detailed Test Results

```text
test_admin_stats_aggregates_revenue_occupancy_categories_and_excludes_cancelled (test_admin_stats.TestAdminStatsAPI) ... ok
test_admin_stats_handles_empty_database_cleanly (test_admin_stats.TestAdminStatsAPI) ... ok
test_admin_stats_requires_authentication_and_admin_role (test_admin_stats.TestAdminStatsAPI) ... ok
test_auth_me_requires_valid_bearer_token (test_auth.TestAuthAPI) ... ok
test_database_rejects_in_memory_path (test_auth.TestAuthAPI) ... ok
test_expired_and_tampered_jwt_tokens_are_rejected (test_auth.TestAuthAPI) ... ok
test_login_with_valid_credentials_returns_jwt (test_auth.TestAuthAPI) ... ok
test_login_with_wrong_password_or_unknown_email_returns_401 (test_auth.TestAuthAPI) ... ok
test_public_register_blocks_self_assignment_as_admin (test_auth.TestAuthAPI) ... ok
test_register_admin_with_valid_invite_secret_succeeds_and_wrong_secret_fails (test_auth.TestAuthAPI) ... ok
test_register_duplicate_email_case_insensitive_returns_409 (test_auth.TestAuthAPI) ... ok
test_register_rejects_short_password_and_invalid_email (test_auth.TestAuthAPI) ... ok
test_register_user_returns_201_and_jwt_token_with_user_role (test_auth.TestAuthAPI) ... ok
test_admin_can_add_seats_and_non_admin_is_forbidden (test_bookings.TestBookingsAPI) ... ok
test_book_tickets_decrements_seats_and_preserves_price_snapshot (test_bookings.TestBookingsAPI) ... ok
test_cancel_booking_enforces_ownership_returns_seats_and_prevents_double_cancel (test_bookings.TestBookingsAPI) ... ok
test_cannot_book_past_event (test_bookings.TestBookingsAPI) ... ok
test_cannot_cancel_booking_after_event_starts (test_bookings.TestBookingsAPI) ... ok
test_exact_seat_exhaustion_and_missing_resource_404_guards (test_bookings.TestBookingsAPI) ... ok
test_invalid_ticket_counts_are_rejected_without_changing_seats (test_bookings.TestBookingsAPI) ... ok
test_my_bookings_returns_only_logged_in_users_bookings (test_bookings.TestBookingsAPI) ... ok
test_admin_csv_export_returns_valid_csv_and_enforces_rbac (test_enterprise_features.TestEnterpriseFeatures) ... ok
test_audit_logs_track_admin_mutations_and_enforce_admin_rbac (test_enterprise_features.TestEnterpriseFeatures) ... ok
test_concurrent_bookings_never_oversell_seats (test_enterprise_features.TestEnterpriseFeatures) ... ok
test_property_based_seat_conservation_invariant (test_enterprise_features.TestEnterpriseFeatures) ... ok
test_rate_limiter_returns_429_when_login_threshold_exceeded (test_enterprise_features.TestEnterpriseFeatures) ... ok
test_swagger_docs_at_api_docs_and_security_headers_present (test_enterprise_features.TestEnterpriseFeatures) ... ok
test_admin_can_create_and_list_upcoming_events_only (test_events.TestEventsAPI) ... ok
test_admin_can_delete_event_and_missing_event_returns_404 (test_events.TestEventsAPI) ... ok
test_duplicate_event_code_on_create_and_update_is_rejected (test_events.TestEventsAPI) ... ok
test_events_endpoints_require_authentication (test_events.TestEventsAPI) ... ok
test_non_admin_cannot_create_update_or_delete_event (test_events.TestEventsAPI) ... ok
test_search_events_by_name_venue_category_date_and_price_range (test_events.TestEventsAPI) ... ok
test_search_rejects_invalid_price_or_date_range (test_events.TestEventsAPI) ... ok

----------------------------------------------------------------------
Ran 34 tests — OK
```

## How to Re-Run Locally

```bash
cd backend
python3 -m unittest discover -s tests -v
# Or with pytest and coverage:
pytest --cov=app --cov-report=term-missing
```
