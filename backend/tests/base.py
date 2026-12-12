"""Shared test base class using an isolated file-backed SQLite database per test."""

import os
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.main import create_app


class APITestCase(unittest.TestCase):
    """Base test case provisioning a fresh on-disk SQLite DB and FastAPI TestClient."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory(prefix="event_booking_test_")
        self.db_path = str(Path(self._tmp_dir.name) / "test_event_booking.db")
        self.app = create_app(db_path=self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._tmp_dir.cleanup()

    def register_and_get_headers(
        self,
        name: str = "Alice User",
        email: str = "alice@example.com",
        password: str = "SecurePass123!",
        role: str = "user",
    ) -> tuple[dict[str, str], dict]:
        """Helper to register a user and return (auth_headers, response_json)."""
        res = self.client.post(
            "/api/auth/register",
            json={
                "name": name,
                "email": email,
                "password": password,
                "role": role,
            },
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        return {"Authorization": f"Bearer {data['access_token']}"}, data
