"""TDD tests for the Event Waitlist & Auto-Notification system."""

from datetime import datetime, timedelta, timezone
import unittest

from tests.base import APITestCase


def _iso_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


class TestWaitlistAPI(APITestCase):
    """Verify sold-out waitlist enrollment, guards, cancellation auto-notifications, and read state."""

    def setUp(self) -> None:
        super().setUp()
        self.admin_headers, _ = self.create_admin_and_get_headers(
            name="Waitlist Admin",
            email="admin@waitlist.com",
            password="AdminPass123!",
        )
        self.alice_headers, _ = self.register_and_get_headers(
            name="Alice Booker",
            email="alice@waitlist.com",
            password="UserPass123!",
        )
        self.bob_headers, _ = self.register_and_get_headers(
            name="Bob Waiter",
            email="bob@waitlist.com",
            password="UserPass123!",
        )
        self.carol_headers, _ = self.register_and_get_headers(
            name="Carol Waiter",
            email="carol@waitlist.com",
            password="UserPass123!",
        )

    def _create_event(self, **overrides) -> dict:
        payload = {
            "event_code": "WL-01",
            "name": "Sold Out Symphony",
            "venue": "Royal Hall",
            "category": "concert",
            "date_time": _iso_offset(10),
            "ticket_price": 750.0,
            "seats_available": 2,
        }
        payload.update(overrides)
        res = self.client.post("/api/events", json=payload, headers=self.admin_headers)
        self.assertEqual(res.status_code, 201, res.text)
        return res.json()

    def test_waitlist_and_notifications_require_authentication(self) -> None:
        self.assertEqual(self.client.post("/api/events/1/waitlist").status_code, 401)
        self.assertEqual(self.client.delete("/api/events/1/waitlist").status_code, 401)
        self.assertEqual(self.client.get("/api/waitlist/me").status_code, 401)
        self.assertEqual(self.client.get("/api/notifications/me").status_code, 401)

    def test_waitlist_guards_available_seats_past_event_duplicate_and_leave(self) -> None:
        ev = self._create_event(event_code="WL-GUARD", seats_available=2)

        # Cannot join waitlist when seats are still available
        open_res = self.client.post(f"/api/events/{ev['id']}/waitlist", headers=self.bob_headers)
        self.assertEqual(open_res.status_code, 400)

        # Non-existent event returns 404
        missing_res = self.client.post("/api/events/99999/waitlist", headers=self.bob_headers)
        self.assertEqual(missing_res.status_code, 404)

        # Past sold-out event returns 400
        past_ev = self._create_event(
            event_code="WL-PAST",
            date_time=_iso_offset(-2),
            seats_available=0,
        )
        past_res = self.client.post(f"/api/events/{past_ev['id']}/waitlist", headers=self.bob_headers)
        self.assertEqual(past_res.status_code, 400)

        # Sell out the upcoming event
        book_res = self.client.post(
            f"/api/events/{ev['id']}/book",
            json={"tickets": 2},
            headers=self.alice_headers,
        )
        self.assertEqual(book_res.status_code, 201)

        # Join waitlist succeeds
        join_res = self.client.post(f"/api/events/{ev['id']}/waitlist", headers=self.bob_headers)
        self.assertEqual(join_res.status_code, 201, join_res.text)
        body = join_res.json()
        self.assertEqual(body["event_id"], ev["id"])
        self.assertEqual(body["status"], "waiting")
        self.assertEqual(body["position"], 1)

        # Duplicate join rejected with 409
        dup_res = self.client.post(f"/api/events/{ev['id']}/waitlist", headers=self.bob_headers)
        self.assertEqual(dup_res.status_code, 409)

        # Listed in GET /api/waitlist/me
        my_wl = self.client.get("/api/waitlist/me", headers=self.bob_headers)
        self.assertEqual(my_wl.status_code, 200)
        self.assertEqual(len(my_wl.json()), 1)

        # Leave waitlist succeeds and removes entry
        leave_res = self.client.delete(f"/api/events/{ev['id']}/waitlist", headers=self.bob_headers)
        self.assertEqual(leave_res.status_code, 200)
        my_wl_after = self.client.get("/api/waitlist/me", headers=self.bob_headers)
        self.assertEqual(my_wl_after.json(), [])

    def test_cancellation_auto_notifies_waitlisted_users_and_supports_mark_read(self) -> None:
        ev = self._create_event(event_code="WL-CANCEL", name="Midnight Jazz", seats_available=2)
        booking = self.client.post(
            f"/api/events/{ev['id']}/book",
            json={"tickets": 2},
            headers=self.alice_headers,
        ).json()

        bob_wl = self.client.post(f"/api/events/{ev['id']}/waitlist", headers=self.bob_headers)
        self.assertEqual(bob_wl.status_code, 201)
        self.assertEqual(bob_wl.json()["position"], 1)

        carol_wl = self.client.post(f"/api/events/{ev['id']}/waitlist", headers=self.carol_headers)
        self.assertEqual(carol_wl.status_code, 201)
        self.assertEqual(carol_wl.json()["position"], 2)

        # Alice cancels -> 2 seats become available -> Bob & Carol auto-notified
        cancel_res = self.client.post(
            f"/api/bookings/{booking['id']}/cancel",
            headers=self.alice_headers,
        )
        self.assertEqual(cancel_res.status_code, 200)

        bob_notifs = self.client.get("/api/notifications/me", headers=self.bob_headers)
        self.assertEqual(bob_notifs.status_code, 200)
        self.assertEqual(len(bob_notifs.json()), 1)
        notif = bob_notifs.json()[0]
        self.assertFalse(notif["is_read"])
        self.assertEqual(notif["event_id"], ev["id"])
        self.assertIn("Midnight Jazz", notif["message"])
        self.assertIn("2", notif["message"])

        carol_notifs = self.client.get("/api/notifications/me", headers=self.carol_headers)
        self.assertEqual(len(carol_notifs.json()), 1)

        # Waitlist entry status transitioned to 'notified'
        bob_wl_list = self.client.get("/api/waitlist/me", headers=self.bob_headers).json()
        self.assertEqual(bob_wl_list[0]["status"], "notified")

        # Carol cannot mark Bob's notification read
        other_read = self.client.post(
            f"/api/notifications/{notif['id']}/read",
            headers=self.carol_headers,
        )
        self.assertEqual(other_read.status_code, 404)

        # Bob marks his own notification read
        read_res = self.client.post(
            f"/api/notifications/{notif['id']}/read",
            headers=self.bob_headers,
        )
        self.assertEqual(read_res.status_code, 200)
        self.assertTrue(read_res.json()["is_read"])

    def test_admin_add_seats_also_auto_notifies_waitlisted_users(self) -> None:
        ev = self._create_event(event_code="WL-ADD", name="Tech Expo", seats_available=0)
        join_res = self.client.post(f"/api/events/{ev['id']}/waitlist", headers=self.bob_headers)
        self.assertEqual(join_res.status_code, 201)

        add_res = self.client.post(
            f"/api/events/{ev['id']}/add-seats",
            json={"seats": 10},
            headers=self.admin_headers,
        )
        self.assertEqual(add_res.status_code, 200)

        bob_notifs = self.client.get("/api/notifications/me", headers=self.bob_headers).json()
        self.assertEqual(len(bob_notifs), 1)
        self.assertIn("Tech Expo", bob_notifs[0]["message"])
        self.assertIn("10", bob_notifs[0]["message"])


if __name__ == "__main__":
    unittest.main()
