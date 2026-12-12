"""TDD test suite for Event CRUD, RBAC, unique event codes, and search filters."""

from datetime import datetime, timedelta, timezone
import unittest

from tests.base import APITestCase


def _iso_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


class TestEventsAPI(APITestCase):
    """Verify protected event endpoints, admin RBAC, uniqueness, and search."""

    def setUp(self) -> None:
        super().setUp()
        self.admin_headers, _ = self.register_and_get_headers(
            name="Admin User",
            email="admin@events.com",
            password="AdminPass123!",
            role="admin",
        )
        self.user_headers, _ = self.register_and_get_headers(
            name="Regular User",
            email="user@events.com",
            password="UserPass123!",
            role="user",
        )

    def _create_sample_event(self, **overrides) -> dict:
        payload = {
            "event_code": "EVT-CONCERT-01",
            "name": "Symphony Under the Stars",
            "venue": "Grand Amphitheatre",
            "category": "concert",
            "date_time": _iso_offset(10),
            "ticket_price": 75.0,
            "seats_available": 120,
        }
        payload.update(overrides)
        res = self.client.post("/api/events", json=payload, headers=self.admin_headers)
        self.assertEqual(res.status_code, 201, res.text)
        return res.json()

    def test_events_endpoints_require_authentication(self) -> None:
        self.assertEqual(self.client.get("/api/events").status_code, 401)
        self.assertEqual(self.client.get("/api/events/search").status_code, 401)
        self.assertEqual(self.client.post("/api/events", json={}).status_code, 401)

    def test_non_admin_cannot_create_update_or_delete_event(self) -> None:
        create_res = self.client.post(
            "/api/events",
            json={
                "event_code": "EVT-USER-01",
                "name": "Unauthorized Event",
                "venue": "Hall A",
                "category": "conference",
                "date_time": _iso_offset(5),
                "ticket_price": 50.0,
                "seats_available": 40,
            },
            headers=self.user_headers,
        )
        self.assertEqual(create_res.status_code, 403)

        created = self._create_sample_event()
        event_id = created["id"]

        update_res = self.client.put(
            f"/api/events/{event_id}",
            json={"name": "Hacked Title"},
            headers=self.user_headers,
        )
        self.assertEqual(update_res.status_code, 403)

        delete_res = self.client.delete(
            f"/api/events/{event_id}",
            headers=self.user_headers,
        )
        self.assertEqual(delete_res.status_code, 403)

    def test_admin_can_create_and_list_upcoming_events_only(self) -> None:
        future_later = self._create_sample_event(
            event_code="EVT-LATER",
            name="Tech Summit 2027",
            date_time=_iso_offset(20),
        )
        future_sooner = self._create_sample_event(
            event_code="EVT-SOONER",
            name="Indie Rock Night",
            date_time=_iso_offset(3),
        )
        self._create_sample_event(
            event_code="EVT-PAST",
            name="Yesterday Show",
            date_time=_iso_offset(-2),
        )

        res = self.client.get("/api/events", headers=self.user_headers)
        self.assertEqual(res.status_code, 200)
        events = res.json()
        codes = [ev["event_code"] for ev in events]
        self.assertEqual(codes, [future_sooner["event_code"], future_later["event_code"]])

    def test_duplicate_event_code_on_create_and_update_is_rejected(self) -> None:
        first = self._create_sample_event(event_code="CONF-2026")
        second = self._create_sample_event(event_code="SPORTS-2026", name="Derby Match")

        dup_create = self.client.post(
            "/api/events",
            json={
                "event_code": "conf-2026",
                "name": "Duplicate Event",
                "venue": "Arena",
                "category": "conference",
                "date_time": _iso_offset(8),
                "ticket_price": 40.0,
                "seats_available": 50,
            },
            headers=self.admin_headers,
        )
        self.assertEqual(dup_create.status_code, 409)
        self.assertIn("event code", dup_create.json()["detail"].lower())

        dup_update = self.client.put(
            f"/api/events/{second['id']}",
            json={"event_code": "CONF-2026"},
            headers=self.admin_headers,
        )
        self.assertEqual(dup_update.status_code, 409)

        self_update = self.client.put(
            f"/api/events/{first['id']}",
            json={"event_code": "CONF-2026", "ticket_price": 99.5},
            headers=self.admin_headers,
        )
        self.assertEqual(self_update.status_code, 200)
        self.assertEqual(self_update.json()["ticket_price"], 99.5)

    def test_admin_can_delete_event_and_missing_event_returns_404(self) -> None:
        ev = self._create_sample_event(event_code="DEL-01")
        del_res = self.client.delete(f"/api/events/{ev['id']}", headers=self.admin_headers)
        self.assertEqual(del_res.status_code, 200)

        missing_del = self.client.delete("/api/events/99999", headers=self.admin_headers)
        self.assertEqual(missing_del.status_code, 404)

        missing_put = self.client.put(
            "/api/events/99999",
            json={"name": "Ghost"},
            headers=self.admin_headers,
        )
        self.assertEqual(missing_put.status_code, 404)

    def test_search_events_by_name_venue_category_date_and_price_range(self) -> None:
        self._create_sample_event(
            event_code="SRCH-1",
            name="Jazz Gala",
            venue="Blue Note Hall",
            category="concert",
            date_time=_iso_offset(5),
            ticket_price=45.0,
        )
        self._create_sample_event(
            event_code="SRCH-2",
            name="AI Engineering Conf",
            venue="Convention Center",
            category="conference",
            date_time=_iso_offset(15),
            ticket_price=199.0,
        )
        self._create_sample_event(
            event_code="SRCH-3",
            name="City Finals Football",
            venue="National Stadium",
            category="sports",
            date_time=_iso_offset(25),
            ticket_price=90.0,
        )

        by_name = self.client.get("/api/events/search", params={"name": "jazz"}, headers=self.user_headers)
        self.assertEqual(by_name.status_code, 200)
        self.assertEqual([e["event_code"] for e in by_name.json()], ["SRCH-1"])

        by_venue = self.client.get("/api/events/search", params={"venue": "stadium"}, headers=self.user_headers)
        self.assertEqual([e["event_code"] for e in by_venue.json()], ["SRCH-3"])

        by_category = self.client.get("/api/events/search", params={"category": "conference"}, headers=self.user_headers)
        self.assertEqual([e["event_code"] for e in by_category.json()], ["SRCH-2"])

        by_price = self.client.get(
            "/api/events/search",
            params={"min_price": 50, "max_price": 150},
            headers=self.user_headers,
        )
        self.assertEqual([e["event_code"] for e in by_price.json()], ["SRCH-3"])

        by_date = self.client.get(
            "/api/events/search",
            params={"start_date": _iso_offset(1), "end_date": _iso_offset(18)},
            headers=self.user_headers,
        )
        self.assertEqual([e["event_code"] for e in by_date.json()], ["SRCH-1", "SRCH-2"])

    def test_search_rejects_invalid_price_or_date_range(self) -> None:
        bad_price = self.client.get(
            "/api/events/search",
            params={"min_price": 200, "max_price": 50},
            headers=self.user_headers,
        )
        self.assertEqual(bad_price.status_code, 400)

        bad_date = self.client.get(
            "/api/events/search",
            params={"start_date": "not-a-date"},
            headers=self.user_headers,
        )
        self.assertEqual(bad_date.status_code, 400)


if __name__ == "__main__":
    unittest.main()
