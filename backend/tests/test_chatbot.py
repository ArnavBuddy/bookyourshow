"""TDD tests for the BookYourShow Multi-Agent AI Event Enquiry & Guided Booking Chatbot."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.config import load_dotenv_file, settings
from tests.base import APITestCase


def _iso_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


class TestChatbotAPI(APITestCase):
    """Verify chatbot auth, event enquiries, user bookings, guided booking, and multi-agent Gemini+Groq failover."""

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

    def test_chatbot_handles_singular_sport_city_and_price_queries_locally(self) -> None:
        self._create_event(
            event_code="SPT-01",
            name="Premier T20 Night Clash",
            venue="M. Chinnaswamy Stadium, Bengaluru",
            category="sports",
            ticket_price=1750.0,
        )
        self._create_event(
            event_code="CON-02",
            name="Arijit Singh Live",
            venue="JLN Stadium, New Delhi",
            category="concert",
            ticket_price=2499.0,
        )

        sport_res = self.client.post(
            "/api/chat",
            json={"message": "list ongoing sport events"},
            headers=self.alice_headers,
        )
        self.assertEqual(sport_res.status_code, 200)
        self.assertIn("Premier T20 Night Clash", sport_res.json()["reply"])
        self.assertNotIn("Arijit Singh Live", sport_res.json()["reply"])

        price_res = self.client.post(
            "/api/chat",
            json={"message": "events in Bengaluru under 2000"},
            headers=self.alice_headers,
        )
        self.assertEqual(price_res.status_code, 200)
        self.assertIn("Premier T20 Night Clash", price_res.json()["reply"])
        self.assertNotIn("Arijit Singh Live", price_res.json()["reply"])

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
        self.assertEqual(body["route"], "booking")

        events = self.client.get("/api/events", headers=self.alice_headers).json()
        self.assertEqual(events[0]["seats_available"], 3)

        over_res = self.client.post(
            "/api/chat",
            json={"message": "Book 5 tickets for BOOK-77"},
            headers=self.alice_headers,
        )
        self.assertEqual(over_res.status_code, 200)
        self.assertIsNone(over_res.json()["booking_proposal"])
        self.assertIn("3", over_res.json()["reply"])

    def test_simple_query_uses_gemini_light_then_high_then_groq_fallback(self) -> None:
        self._create_event(event_code="GEM-01", name="Cloud Summit", category="conference")
        attempts: list[tuple[str, str]] = []

        def fake_gemini_call(*, model_name: str, **_kwargs) -> str:
            attempts.append(("gemini", model_name))
            raise RuntimeError(f"HTTP 429: Resource exhausted / quota limit reached for {model_name}")

        def fake_groq_call(*, model_name: str, **_kwargs) -> str:
            attempts.append(("groq", model_name))
            return f"Cloud Summit has 10 seats left (answered by Groq {model_name})."

        with patch.object(settings, "gemini_api_key", "fake-gemini-key"), patch.object(
            settings, "groq_api_key", "fake-groq-key"
        ), patch.object(settings, "gemini_light_model", "gemini-2.5-flash-lite"), patch.object(
            settings, "gemini_high_model", "gemini-2.5-flash"
        ), patch.object(
            settings, "groq_best_model", "llama-3.3-70b-versatile"
        ), patch(
            "app.services.llm_router._MODEL_COOLDOWN_UNTIL", {}
        ), patch(
            "app.services.llm_router.LLMRouter._call_gemini_model",
            side_effect=fake_gemini_call,
        ), patch(
            "app.services.llm_router.LLMRouter._call_groq_model",
            side_effect=fake_groq_call,
        ):
            res = self.client.post(
                "/api/chat",
                json={"message": "Tell me about Cloud Summit"},
                headers=self.alice_headers,
            )
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertEqual(body["mode"], "groq")
            self.assertEqual(body["model_used"], "llama-3.3-70b-versatile")
            self.assertEqual(body["route"], "simple")
            self.assertTrue(body["fallback_used"])
            self.assertEqual(
                attempts,
                [
                    ("gemini", "gemini-2.5-flash-lite"),
                    ("gemini", "gemini-2.5-flash"),
                    ("groq", "llama-3.3-70b-versatile"),
                ],
            )

    def test_complex_query_routes_directly_to_best_free_model_and_fails_over_between_best_models(self) -> None:
        self._create_event(event_code="CON-01", name="Neon Rock Live", category="concert", ticket_price=1500.0)
        self._create_event(event_code="SPT-02", name="Premier T20 Clash", category="sports", ticket_price=1800.0)
        attempts: list[tuple[str, str]] = []

        def fake_gemini_call(*, model_name: str, **_kwargs) -> str:
            attempts.append(("gemini", model_name))
            if model_name == "gemini-2.5-flash":
                raise RuntimeError("HTTP 429: quota exceeded")
            return "Fallback light response"

        def fake_groq_call(*, model_name: str, **_kwargs) -> str:
            attempts.append(("groq", model_name))
            return "Comparison: Neon Rock Live is cheaper for a group of 4."

        with patch.object(settings, "gemini_api_key", "fake-gemini-key"), patch.object(
            settings, "groq_api_key", "fake-groq-key"
        ), patch.object(settings, "gemini_light_model", "gemini-2.5-flash-lite"), patch.object(
            settings, "gemini_high_model", "gemini-2.5-flash"
        ), patch.object(
            settings, "groq_best_model", "llama-3.3-70b-versatile"
        ), patch.object(
            settings, "complex_primary_provider", "gemini"
        ), patch(
            "app.services.llm_router._MODEL_COOLDOWN_UNTIL", {}
        ), patch(
            "app.services.llm_router.LLMRouter._call_gemini_model",
            side_effect=fake_gemini_call,
        ), patch(
            "app.services.llm_router.LLMRouter._call_groq_model",
            side_effect=fake_groq_call,
        ):
            res = self.client.post(
                "/api/chat",
                json={
                    "message": "Compare the best concert and sports events and recommend which gives better value for a group of 4?"
                },
                headers=self.alice_headers,
            )
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertEqual(body["mode"], "groq")
            self.assertEqual(body["model_used"], "llama-3.3-70b-versatile")
            self.assertEqual(body["route"], "complex")
            self.assertTrue(body["fallback_used"])
            # Complex route skips gemini-2.5-flash-lite and jumps straight to best Gemini -> best Groq
            self.assertEqual(
                attempts,
                [
                    ("gemini", "gemini-2.5-flash"),
                    ("groq", "llama-3.3-70b-versatile"),
                ],
            )

    def test_groq_only_configuration_works_without_gemini_key(self) -> None:
        self._create_event(event_code="GRQ-01", name="Jazz Night", category="concert")
        attempts: list[tuple[str, str]] = []

        def fake_groq_call(*, model_name: str, **_kwargs) -> str:
            attempts.append(("groq", model_name))
            return "Jazz Night is available with 10 seats."

        with patch.object(settings, "gemini_api_key", None), patch.object(
            settings, "groq_api_key", "fake-groq-only-key"
        ), patch.object(
            settings, "groq_best_model", "llama-3.3-70b-versatile"
        ), patch(
            "app.services.llm_router._MODEL_COOLDOWN_UNTIL", {}
        ), patch(
            "app.services.llm_router.LLMRouter._call_groq_model",
            side_effect=fake_groq_call,
        ):
            res = self.client.post(
                "/api/chat",
                json={"message": "What jazz events are coming up?"},
                headers=self.alice_headers,
            )
            self.assertEqual(res.status_code, 200, res.text)
            body = res.json()
            self.assertEqual(body["mode"], "groq")
            self.assertEqual(body["model_used"], "llama-3.3-70b-versatile")
            self.assertFalse(body["fallback_used"])
            self.assertEqual(attempts, [("groq", "llama-3.3-70b-versatile")])

    def test_dotenv_loader_reads_gemini_and_groq_keys_and_models(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                'GEMINI_API_KEY="my-free-studio-key"\n'
                'GROQ_API_KEY="gsk_my_free_groq_key"\n'
                "GEMINI_LIGHT_MODEL=gemini-2.5-flash-lite\n"
                "GEMINI_HIGH_MODEL=gemini-2.5-flash\n"
                "GROQ_BEST_MODEL=llama-3.3-70b-versatile\n",
                encoding="utf-8",
            )
            parsed = load_dotenv_file(env_path)
            self.assertEqual(parsed["GEMINI_API_KEY"], "my-free-studio-key")
            self.assertEqual(parsed["GROQ_API_KEY"], "gsk_my_free_groq_key")
            self.assertEqual(parsed["GEMINI_LIGHT_MODEL"], "gemini-2.5-flash-lite")
            self.assertEqual(parsed["GROQ_BEST_MODEL"], "llama-3.3-70b-versatile")


if __name__ == "__main__":
    unittest.main()
