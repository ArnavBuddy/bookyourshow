"""Shared test base class using an isolated file-backed SQLite database per test."""

from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.main import create_app
from app.repositories.user_repo import UserRepository
from app.security import create_access_token, hash_password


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
    ) -> tuple[dict[str, str], dict]:
        """Register a standard user via public API and return (auth_headers, response_json)."""
        res = self.client.post(
            "/api/auth/register",
            json={
                "name": name,
                "email": email,
                "password": password,
            },
        )
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        return {"Authorization": f"Bearer {data['access_token']}"}, data

    def create_admin_and_get_headers(
        self,
        name: str = "Admin User",
        email: str = "admin@example.com",
        password: str = "AdminPass123!",
    ) -> tuple[dict[str, str], dict]:
        """Provision an admin account directly in SQLite (simulating DB seed/migration)."""
        user_repo = UserRepository(self.app.state.db)
        user = user_repo.create(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
        )
        token = create_access_token(
            subject=user["id"],
            email=user["email"],
            role=user["role"],
        )
        data = {"access_token": token, "token_type": "bearer", "user": user}
        return {"Authorization": f"Bearer {token}"}, data
