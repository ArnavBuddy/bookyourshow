"""TDD test suite for ticket bookings, seat additions, and cancellation business rules."""

from datetime import datetime, timedelta, timezone
import unittest

from tests.base import APITestCase


def _iso_offset(days: int = 0, hours: int = 0) -> str:
    return (
        datetime.now(timezone.utc) + timedelta(days=days, hours=hours)
    ).replace(microsecond=0).isoformat()


class TestBookingsAPI(APITestCase):
    """Verify booking, add-seats, user history, and cancellation rules."""

    def setUp(self) -> None:
        super().setUp()
        self.admin_headers, self.admin_auth = self.register_and_get_headers(
            name="Admin One",
            email="admin@bookings.com",
            password="AdminPass123!",
            role="admin",
        )
        self.alice_headers, self.alice_auth = self.register_and_get_headers(
            name="Alice",
            email="alice@bookings.com",
            password="AlicePass123!",
            role="user",
        )
        self.bob_headers, self.bob_auth = self.register_and_get_headers(
            name="Bob",
            email="bob@bookings.com",
            password="BobPass123!",
            role="user",
        )

    def _create_event(self, **overrides) -> dict:
        payload = {
            "event_code": "BOOK-EVT-01",
            "name": "DevOps World Summit",
            "venue": "Metro Convention Hall",
            "category": "conference",
            "date_time": _iso_offset(days=7),
            "ticket_price": 120.0,
            "seats_available": 10,
        }
        payload.update(overrides)
        res = self.client.post("/api/events", json=payload, headers=self.admin_headers)
        self.assertEqual(res.status_code, 201, res.text)
        return res.json()

    def _get_event_seats(self, event_id: int) -> int:
        res = self.client.get("/api/events", params={"include_past": True}, headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        for ev in res.json():
            if ev["id"] == event_id:
                return ev["seats_available"]
        self.fail(f"Event {event_id} not found")

    def test_book_tickets_decrements_seats_and_preserves_price_snapshot(self) -> None:
        event = self._create_event(ticket_price=80.0, seats_available=10)

        book_res = self.client.post(
            f"/api/events/{event['id']}/book",
            json={"tickets": 3},
            headers=self.alice_headers,
        )
        self.assertEqual(book_res.status_code, 201, book_res.text)
        booking = book_res.json()
        self.assertEqual(booking["user_id"], self.alice_auth["user"]["id"])
        self.assertEqual(booking["event_id"], event["id"])
        self.assertEqual(booking["tickets"], 3)
        self.assertEqual(booking["total_price"], 240.0)
        self.assertEqual(booking["status"], "confirmed")
        self.assertIn("booked_at", booking)
        self.assertEqual(self._get_event_seats(event["id"]), 7)

        # Updating event price later must NOT change the historical booking total_price
        update_res = self.client.put(
            f"/api/events/{event['id']}",
            json={"ticket_price": 150.0},
            headers=self.admin_headers,
        )
        self.assertEqual(update_res.status_code, 200)

        my_bookings = self.client.get("/api/bookings/me", headers=self.alice_headers).json()
        self.assertEqual(len(my_bookings), 1)
        self.assertEqual(my_bookings[0]["total_price"], 240.0)

    def test_invalid_ticket_counts_are_rejected_without_changing_seats(self) -> None:
        event = self._create_event(seats_available=5)

        for bad_payload in [
            {"tickets": 0},
            {"tickets": -3},
            {"tickets": 1.5},
            {"tickets": True},
            {"tickets": "two"},
            {"tickets": 6},
        ]:
            res = self.client.post(
                f"/api/events/{event['id']}/book",
                json=bad_payload,
                headers=self.alice_headers,
            )
            self.assertIn(res.status_code, (400, 422), f"Payload {bad_payload} returned {res.status_code}")
            self.assertEqual(self._get_event_seats(event["id"]), 5)

    def test_cannot_book_past_event(self) -> None:
        past_event = self._create_event(
            event_code="PAST-01",
            date_time=_iso_offset(hours=-2),
            seats_available=20,
        )
        res = self.client.post(
            f"/api/events/{past_event['id']}/book",
            json={"tickets": 2},
            headers=self.alice_headers,
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("past", res.json()["detail"].lower())
        self.assertEqual(self._get_event_seats(past_event["id"]), 20)

    def test_admin_can_add_seats_and_non_admin_is_forbidden(self) -> None:
        event = self._create_event(seats_available=10)

        user_try = self.client.post(
            f"/api/events/{event['id']}/add-seats",
            json={"seats": 50},
            headers=self.alice_headers,
        )
        self.assertEqual(user_try.status_code, 403)

        bad_seats = self.client.post(
            f"/api/events/{event['id']}/add-seats",
            json={"seats": 0},
            headers=self.admin_headers,
        )
        self.assertIn(bad_seats.status_code, (400, 422))

        ok_res = self.client.post(
            f"/api/events/{event['id']}/add-seats",
            json={"seats": 50},
            headers=self.admin_headers,
        )
        self.assertEqual(ok_res.status_code, 200)
        self.assertEqual(ok_res.json()["seats_available"], 60)

    def test_my_bookings_returns_only_logged_in_users_bookings(self) -> None:
        event = self._create_event(seats_available=20)
        self.client.post(f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=self.alice_headers)
        self.client.post(f"/api/events/{event['id']}/book", json={"tickets": 4}, headers=self.bob_headers)

        alice_list = self.client.get("/api/bookings/me", headers=self.alice_headers).json()
        bob_list = self.client.get("/api/bookings/me", headers=self.bob_headers).json()

        self.assertEqual(len(alice_list), 1)
        self.assertEqual(alice_list[0]["tickets"], 2)
        self.assertEqual(len(bob_list), 1)
        self.assertEqual(bob_list[0]["tickets"], 4)

    def test_cancel_booking_enforces_ownership_returns_seats_and_prevents_double_cancel(self) -> None:
        event = self._create_event(seats_available=10)
        booking = self.client.post(
            f"/api/events/{event['id']}/book",
            json={"tickets": 4},
            headers=self.alice_headers,
        ).json()
        self.assertEqual(self._get_event_seats(event["id"]), 6)

        bob_cancel = self.client.post(f"/api/bookings/{booking['id']}/cancel", headers=self.bob_headers)
        self.assertEqual(bob_cancel.status_code, 403)
        admin_cancel = self.client.post(f"/api/bookings/{booking['id']}/cancel", headers=self.admin_headers)
        self.assertEqual(admin_cancel.status_code, 403)
        self.assertEqual(self._get_event_seats(event["id"]), 6)

        alice_cancel = self.client.post(f"/api/bookings/{booking['id']}/cancel", headers=self.alice_headers)
        self.assertEqual(alice_cancel.status_code, 200)
        self.assertEqual(alice_cancel.json()["status"], "cancelled")
        self.assertFalse(alice_cancel.json()["can_cancel"])
        self.assertEqual(self._get_event_seats(event["id"]), 10)

        second_cancel = self.client.post(f"/api/bookings/{booking['id']}/cancel", headers=self.alice_headers)
        self.assertIn(second_cancel.status_code, (400, 409))
        self.assertEqual(self._get_event_seats(event["id"]), 10)

    def test_cannot_cancel_booking_after_event_starts(self) -> None:
        event = self._create_event(date_time=_iso_offset(hours=5), seats_available=10)
        booking = self.client.post(
            f"/api/events/{event['id']}/book",
            json={"tickets": 2},
            headers=self.alice_headers,
        ).json()

        self.client.put(
            f"/api/events/{event['id']}",
            json={"date_time": _iso_offset(hours=-1)},
            headers=self.admin_headers,
        )

        cancel_res = self.client.post(f"/api/bookings/{booking['id']}/cancel", headers=self.alice_headers)
        self.assertEqual(cancel_res.status_code, 400)
        self.assertIn("started", cancel_res.json()["detail"].lower())
        self.assertEqual(self._get_event_seats(event["id"]), 8)

    def test_exact_seat_exhaustion_and_missing_resource_404_guards(self) -> None:
        event = self._create_event(seats_available=3)

        exact_ok = self.client.post(
            f"/api/events/{event['id']}/book",
            json={"tickets": 3},
            headers=self.alice_headers,
        )
        self.assertEqual(exact_ok.status_code, 201)
        self.assertEqual(self._get_event_seats(event["id"]), 0)

        sold_out = self.client.post(
            f"/api/events/{event['id']}/book",
            json={"tickets": 1},
            headers=self.bob_headers,
        )
        self.assertEqual(sold_out.status_code, 400)

        self.assertEqual(
            self.client.post("/api/events/99999/book", json={"tickets": 1}, headers=self.alice_headers).status_code,
            404,
        )
        self.assertEqual(
            self.client.post("/api/events/99999/add-seats", json={"seats": 10}, headers=self.admin_headers).status_code,
            404,
        )
        self.assertEqual(
            self.client.post("/api/bookings/99999/cancel", headers=self.alice_headers).status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
