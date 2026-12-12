"""TDD tests for audit logs, CSV export, rate limiting, security headers, concurrency, and property invariants."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import random
import unittest
from unittest.mock import patch

from app.config import settings
from tests.base import APITestCase


def _iso_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


class TestEnterpriseFeatures(APITestCase):
    """Verify audit trail, CSV export, security middleware, concurrency safety, and seat invariants."""

    def setUp(self) -> None:
        super().setUp()
        self.admin_headers, _ = self.create_admin_and_get_headers(
            name="Admin Auditor",
            email="admin@enterprise.com",
            password="AdminPass123!",
        )
        self.user_headers, _ = self.register_and_get_headers(
            name="Bob Buyer",
            email="bob@enterprise.com",
            password="UserPass123!",
        )

    def _create_event(self, **overrides) -> dict:
        payload = {
            "event_code": "ENT-01",
            "name": "Enterprise Summit",
            "venue": "Grand Arena",
            "category": "conference",
            "date_time": _iso_offset(14),
            "ticket_price": 500.0,
            "seats_available": 20,
        }
        payload.update(overrides)
        res = self.client.post("/api/events", json=payload, headers=self.admin_headers)
        self.assertEqual(res.status_code, 201, res.text)
        return res.json()

    def test_swagger_docs_at_api_docs_and_security_headers_present(self) -> None:
        docs_res = self.client.get("/api/docs")
        self.assertEqual(docs_res.status_code, 200)
        self.assertEqual(docs_res.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(docs_res.headers.get("x-frame-options"), "DENY")
        self.assertIn("strict-origin", docs_res.headers.get("referrer-policy", ""))

    def test_audit_logs_track_admin_mutations_and_enforce_admin_rbac(self) -> None:
        self.assertEqual(self.client.get("/api/admin/audit-logs").status_code, 401)
        self.assertEqual(
            self.client.get("/api/admin/audit-logs", headers=self.user_headers).status_code,
            403,
        )

        ev = self._create_event(event_code="AUD-01", name="Audit Concert")
        self.client.put(
            f"/api/events/{ev['id']}",
            json={"name": "Audit Concert v2"},
            headers=self.admin_headers,
        )
        self.client.post(
            f"/api/events/{ev['id']}/add-seats",
            json={"seats": 25},
            headers=self.admin_headers,
        )
        self.client.delete(f"/api/events/{ev['id']}", headers=self.admin_headers)

        logs_res = self.client.get("/api/admin/audit-logs", headers=self.admin_headers)
        self.assertEqual(logs_res.status_code, 200, logs_res.text)
        actions = [entry["action"] for entry in logs_res.json()]
        self.assertEqual(
            actions[:4],
            ["EVENT_DELETED", "SEATS_ADDED", "EVENT_UPDATED", "EVENT_CREATED"],
        )
        self.assertEqual(logs_res.json()[0]["actor_email"], "admin@enterprise.com")

    def test_admin_csv_export_returns_valid_csv_and_enforces_rbac(self) -> None:
        self.assertEqual(self.client.get("/api/admin/export/bookings.csv").status_code, 401)
        self.assertEqual(
            self.client.get("/api/admin/export/bookings.csv", headers=self.user_headers).status_code,
            403,
        )

        ev = self._create_event(event_code="CSV-01", name="CSV Jazz Night", ticket_price=300.0)
        self.client.post(
            f"/api/events/{ev['id']}/book",
            json={"tickets": 2},
            headers=self.user_headers,
        )

        csv_res = self.client.get("/api/admin/export/bookings.csv", headers=self.admin_headers)
        self.assertEqual(csv_res.status_code, 200, csv_res.text)
        self.assertIn("text/csv", csv_res.headers.get("content-type", ""))
        lines = [line for line in csv_res.text.strip().splitlines() if line]
        self.assertGreaterEqual(len(lines), 2)
        self.assertIn("booking_id,user_name,user_email,event_code", lines[0])
        self.assertIn("CSV-01", lines[1])
        self.assertIn("600.0", lines[1])

    def test_rate_limiter_returns_429_when_login_threshold_exceeded(self) -> None:
        with patch.object(settings, "rate_limit_enabled", True), patch.object(
            settings, "rate_limit_max_requests", 3
        ):
            statuses = []
            for _ in range(5):
                res = self.client.post(
                    "/api/auth/login",
                    json={"email": "bob@enterprise.com", "password": "wrong"},
                )
                statuses.append(res.status_code)
            self.assertIn(429, statuses)

    def test_concurrent_bookings_never_oversell_seats(self) -> None:
        event = self._create_event(event_code="RACE-01", seats_available=5)

        def attempt_book(_idx: int) -> int:
            res = self.client.post(
                f"/api/events/{event['id']}/book",
                json={"tickets": 2},
                headers=self.user_headers,
            )
            return res.status_code

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(attempt_book, range(8)))

        succeeded = results.count(201)
        rejected = results.count(400)
        self.assertEqual(succeeded, 2)  # 2 * 2 = 4 seats sold; 1 seat left; 3rd cannot buy 2
        self.assertEqual(rejected, 6)

        events = self.client.get("/api/events", headers=self.admin_headers).json()
        remaining = next(e["seats_available"] for e in events if e["id"] == event["id"])
        self.assertEqual(remaining, 1)

    def test_property_based_seat_conservation_invariant(self) -> None:
        """Randomized sequence of books, cancels, and seat additions must conserve seats exactly."""
        rng = random.Random(42)
        initial_seats = 15
        added_seats = 0
        active_bookings: list[tuple[int, int]] = []  # (booking_id, tickets)
        event = self._create_event(event_code="PROP-01", seats_available=initial_seats)

        for _ in range(40):
            op = rng.choice(["book", "book", "cancel", "add_seats"])
            if op == "book":
                qty = rng.randint(0, 6)
                res = self.client.post(
                    f"/api/events/{event['id']}/book",
                    json={"tickets": qty},
                    headers=self.user_headers,
                )
                if res.status_code == 201:
                    active_bookings.append((res.json()["id"], qty))
            elif op == "cancel" and active_bookings:
                idx = rng.randrange(len(active_bookings))
                bid, _qty = active_bookings.pop(idx)
                res = self.client.post(f"/api/bookings/{bid}/cancel", headers=self.user_headers)
                self.assertEqual(res.status_code, 200)
                # Double-cancel must always fail
                dup = self.client.post(f"/api/bookings/{bid}/cancel", headers=self.user_headers)
                self.assertEqual(dup.status_code, 409)
            elif op == "add_seats":
                delta = rng.randint(1, 5)
                res = self.client.post(
                    f"/api/events/{event['id']}/add-seats",
                    json={"seats": delta},
                    headers=self.admin_headers,
                )
                self.assertEqual(res.status_code, 200)
                added_seats += delta

            # Verify conservation invariant after every single step
            events = self.client.get("/api/events", headers=self.admin_headers).json()
            seats_now = next(e["seats_available"] for e in events if e["id"] == event["id"])
            confirmed_tickets = sum(qty for _, qty in active_bookings)
            self.assertGreaterEqual(seats_now, 0)
            self.assertEqual(initial_seats + added_seats - confirmed_tickets, seats_now)


if __name__ == "__main__":
    unittest.main()
