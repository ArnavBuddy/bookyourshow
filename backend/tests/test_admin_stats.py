"""TDD test suite for Admin Analytics API (GET /api/admin/stats)."""

from datetime import datetime, timedelta, timezone
import unittest

from tests.base import APITestCase


def _iso_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


class TestAdminStatsAPI(APITestCase):
    """Verify RBAC protection and accuracy of admin analytics metrics."""

    def setUp(self) -> None:
        super().setUp()
        self.admin_headers, _ = self.create_admin_and_get_headers(
            name="Admin Stats",
            email="admin@stats.com",
            password="AdminPass123!",
        )
        self.user_headers, _ = self.register_and_get_headers(
            name="Alice Attendee",
            email="alice@stats.com",
            password="UserPass123!",
        )

    def _create_event(self, **overrides) -> dict:
        payload = {
            "event_code": "STAT-01",
            "name": "Symphony Live",
            "venue": "Grand Hall",
            "category": "concert",
            "date_time": _iso_offset(10),
            "ticket_price": 100.0,
            "seats_available": 10,
        }
        payload.update(overrides)
        res = self.client.post("/api/events", json=payload, headers=self.admin_headers)
        self.assertEqual(res.status_code, 201, res.text)
        return res.json()

    def test_admin_stats_requires_authentication_and_admin_role(self) -> None:
        unauth = self.client.get("/api/admin/stats")
        self.assertEqual(unauth.status_code, 401)

        forbidden = self.client.get("/api/admin/stats", headers=self.user_headers)
        self.assertEqual(forbidden.status_code, 403)

    def test_admin_stats_handles_empty_database_cleanly(self) -> None:
        res = self.client.get("/api/admin/stats", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual(data["summary"]["total_events"], 0)
        self.assertEqual(data["summary"]["total_revenue"], 0.0)
        self.assertEqual(data["summary"]["total_tickets_sold"], 0)
        self.assertEqual(data["revenue_by_event"], [])
        self.assertEqual(data["category_breakdown"], [])
        self.assertEqual(data["recent_bookings"], [])

    def test_admin_stats_aggregates_revenue_occupancy_categories_and_excludes_cancelled(self) -> None:
        concert = self._create_event(
            event_code="CON-1",
            name="Rock Night",
            category="concert",
            ticket_price=100.0,
            seats_available=10,
        )
        conf = self._create_event(
            event_code="CONF-1",
            name="AI Conf",
            category="conference",
            ticket_price=250.0,
            seats_available=4,
        )
        self._create_event(
            event_code="PAST-1",
            name="Old Show",
            category="concert",
            date_time=_iso_offset(-3),
            ticket_price=50.0,
            seats_available=0,
        )

        # Confirmed booking: 4 tickets @ 100 = 400
        b1 = self.client.post(
            f"/api/events/{concert['id']}/book",
            json={"tickets": 4},
            headers=self.user_headers,
        ).json()
        # Confirmed then cancelled booking: 2 tickets @ 100 -> must NOT count in revenue/sold
        b2 = self.client.post(
            f"/api/events/{concert['id']}/book",
            json={"tickets": 2},
            headers=self.user_headers,
        ).json()
        cancel_res = self.client.post(
            f"/api/bookings/{b2['id']}/cancel",
            headers=self.user_headers,
        )
        self.assertEqual(cancel_res.status_code, 200)

        # Sell out conference: 4 tickets @ 250 = 1000
        self.client.post(
            f"/api/events/{conf['id']}/book",
            json={"tickets": 4},
            headers=self.user_headers,
        )

        res = self.client.get("/api/admin/stats", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()

        summary = data["summary"]
        self.assertEqual(summary["total_events"], 3)
        self.assertEqual(summary["upcoming_events"], 2)
        self.assertEqual(summary["sold_out_events"], 2)  # conf (0) + past (0)
        self.assertEqual(summary["total_seats_available"], 6)
        self.assertEqual(summary["total_tickets_sold"], 8)  # 4 + 4 (cancelled excluded)
        self.assertEqual(summary["total_revenue"], 1400.0)  # 400 + 1000
        self.assertEqual(summary["confirmed_bookings"], 2)
        self.assertEqual(summary["cancelled_bookings"], 1)

        # Revenue by event ordered descending: AI Conf (1000, 100% occupancy) then Rock Night (400, 40% occupancy)
        rev_events = data["revenue_by_event"]
        self.assertEqual(rev_events[0]["event_code"], "CONF-1")
        self.assertEqual(rev_events[0]["revenue"], 1000.0)
        self.assertEqual(rev_events[0]["occupancy_pct"], 100.0)

        self.assertEqual(rev_events[1]["event_code"], "CON-1")
        self.assertEqual(rev_events[1]["revenue"], 400.0)
        self.assertEqual(rev_events[1]["occupancy_pct"], 40.0)

        # Category breakdown: concert (2 events, 4 sold, 400 rev), conference (1 event, 4 sold, 1000 rev)
        cats = {c["category"]: c for c in data["category_breakdown"]}
        self.assertEqual(cats["concert"]["event_count"], 2)
        self.assertEqual(cats["concert"]["revenue"], 400.0)
        self.assertEqual(cats["conference"]["event_count"], 1)
        self.assertEqual(cats["conference"]["revenue"], 1000.0)

        # Recent bookings includes all 3 bookings (confirmed + cancelled)
        self.assertEqual(len(data["recent_bookings"]), 3)
        self.assertEqual(data["recent_bookings"][-1]["id"], b1["id"])


if __name__ == "__main__":
    unittest.main()
