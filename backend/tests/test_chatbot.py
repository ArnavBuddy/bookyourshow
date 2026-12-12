"""TDD tests for the StagePass AI Event Enquiry & Guided Booking Chatbot."""

from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import patch

from app.config import settings
from tests.base import APITestCase


def _iso_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


class TestChatbotAPI(APITestCase):
    """Verify chatbot authentication, event enquiries, user booking lookups, guided bookings, and Gemini fallback."""

    def setUp(self) -> None:
        super().setUp()
        self.admin_headers, _ = self.create_admin_and_get_headers(
            name="Chat Admin",
            email="admin@chat.com",
            password="AdminPass123!",
        )
        self.alice_headers, _ = self.register_and_get_headers(
            name="Alice Chatter",
            email="alice@chat.com",
            password="UserPass123!",
        )
        self.bob_headers, _ = self.register_and_get_headers(
            name="Bob Chatter",
            email="bob@chat.com",
            password="UserPass123!",
        )

    def _create_event(self, **overrides) -> dict:
        payload = {
            "event_code": "CHAT-01",
            "name": "Neon Rock Live",
            "venue": "Skyline Arena",
            "category": "concert",
            "date_time": _iso_offset(12),
            "ticket_price": 800.0,
            "seats_available": 10,
        }
        payload.update(overrides)
        res = self.client.post("/api/events", json=payload, headers=self.admin_headers)
        self.assertEqual(res.status_code, 201, res.text)
        return res.json()

    def test_chatbot_requires_authentication(self) -> None:
        res = self.client.post("/api/chat", json={"message": "Show upcoming events"})
        self.assertEqual(res.status_code, 401)

    def test_chatbot_answers_event_enquiries_and_filters_by_category(self) -> None:
        self._create_event(event_code="CON-10", name="Neon Rock Live", category="concert")
        self._create_event(
            event_code="CONF-20",
            name="AI Builders Summit",
            venue="Tech Park",
            category="conference",
            ticket_price=1200.0,
        )
        self._create_event(
            event_code="PAST-99",
            name="Old Concert",
            category="concert",
            date_time=_iso_offset(-3),
        )

        res = self.client.post(
            "/api/chat",
            json={"message": "What upcoming concerts are available?"},
            headers=self.alice_headers,
        )
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertIn("Neon Rock Live", data["reply"])
        self.assertNotIn("Old Concert", data["reply"])
        self.assertEqual(data["mode"], "local")

    def test_chatbot_checks_logged_in_users_bookings_with_isolation(self) -> None:
        ev = self._create_event(event_code="BK-01", name="Symphony Gala", ticket_price=500.0)
        self.client.post(
            f"/api/events/{ev['id']}/book",
            json={"tickets": 2},
            headers=self.alice_headers,
        )

        alice_res = self.client.post(
            "/api/chat",
            json={"message": "Show my bookings"},
            headers=self.alice_headers,
        )
        self.assertEqual(alice_res.status_code, 200)
        self.assertIn("Symphony Gala", alice_res.json()["reply"])
        self.assertIn("1,000.00", alice_res.json()["reply"])

        bob_res = self.client.post(
            "/api/chat",
            json={"message": "Show my bookings"},
            headers=self.bob_headers,
        )
        self.assertEqual(bob_res.status_code, 200)
        self.assertNotIn("Symphony Gala", bob_res.json()["reply"])

    def test_chatbot_guided_booking_proposal_validates_seats_without_mutating_until_confirmed(self) -> None:
        ev = self._create_event(event_code="BOOK-77", name="Indie Fest", ticket_price=600.0, seats_available=3)

        # Valid proposal
        prop_res = self.client.post(
            "/api/chat",
            json={"message": "Book 2 tickets for BOOK-77"},
            headers=self.alice_headers,
        )
        self.assertEqual(prop_res.status_code, 200, prop_res.text)
        body = prop_res.json()
        self.assertIsNotNone(body["booking_proposal"])
        self.assertEqual(body["booking_proposal"]["event_id"], ev["id"])
        self.assertEqual(body["booking_proposal"]["tickets"], 2)
        self.assertEqual(body["booking_proposal"]["total_price"], 1200.0)

        # Seats must NOT be deducted yet (only after explicit booking confirmation via /api/events/:id/book)
        events = self.client.get("/api/events", headers=self.alice_headers).json()
        self.assertEqual(events[0]["seats_available"], 3)

        # Requesting more tickets than available returns a helpful error without a booking proposal
        over_res = self.client.post(
            "/api/chat",
            json={"message": "Book 5 tickets for BOOK-77"},
            headers=self.alice_headers,
        )
        self.assertEqual(over_res.status_code, 200)
        self.assertIsNone(over_res.json()["booking_proposal"])
        self.assertIn("3", over_res.json()["reply"])

    def test_chatbot_uses_gemini_api_when_key_set_and_falls_back_on_error(self) -> None:
        self._create_event(event_code="GEM-01", name="Cloud Summit", category="conference")

        with patch.object(settings, "gemini_api_key", "fake-free-tier-key"):
            with patch(
                "app.services.chat_service.ChatService._call_gemini_api",
                return_value="Cloud Summit is coming up at Skyline Arena with 10 seats left!",
            ) as mock_gemini:
                res = self.client.post(
                    "/api/chat",
                    json={"message": "Tell me about Cloud Summit"},
                    headers=self.alice_headers,
                )
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.json()["mode"], "gemini")
                self.assertIn("Cloud Summit", res.json()["reply"])
                mock_gemini.assert_called_once()

            # Graceful fallback if Gemini API errors out
            with patch(
                "app.services.chat_service.ChatService._call_gemini_api",
                side_effect=RuntimeError("API quota exceeded"),
            ):
                res_fb = self.client.post(
                    "/api/chat",
                    json={"message": "Show upcoming events"},
                    headers=self.alice_headers,
                )
                self.assertEqual(res_fb.status_code, 200)
                self.assertEqual(res_fb.json()["mode"], "local")
                self.assertIn("Cloud Summit", res_fb.json()["reply"])


if __name__ == "__main__":
    unittest.main()
