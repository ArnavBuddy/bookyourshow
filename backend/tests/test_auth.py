"""TDD test suite for user registration, login, RBAC hardening, and JWT authentication."""

import unittest
from unittest.mock import patch

from app.config import settings
from app.database import Database
from app.security import create_access_token, decode_access_token
from tests.base import APITestCase


class TestAuthAPI(APITestCase):
    """Verify registration, login, validation, RBAC restrictions, and JWT security."""

    def test_database_rejects_in_memory_path(self) -> None:
        with self.assertRaises(ValueError):
            Database(":memory:")

    def test_register_user_returns_201_and_jwt_token_with_user_role(self) -> None:
        response = self.client.post(
            "/api/auth/register",
            json={
                "name": "Arnav Majithia",
                "email": "arnav@example.com",
                "password": "Password123!",
            },
        )
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertIn("access_token", body)
        self.assertEqual(body["token_type"], "bearer")
        self.assertEqual(body["user"]["name"], "Arnav Majithia")
        self.assertEqual(body["user"]["email"], "arnav@example.com")
        self.assertEqual(body["user"]["role"], "user")
        self.assertNotIn("password", body["user"])
        self.assertNotIn("password_hash", body["user"])

    def test_public_register_blocks_self_assignment_as_admin(self) -> None:
        response = self.client.post(
            "/api/auth/register",
            json={
                "name": "Sneaky User",
                "email": "sneaky@example.com",
                "password": "Password123!",
                "role": "admin",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("admin", response.json()["detail"].lower())

    def test_register_admin_with_valid_invite_secret_succeeds_and_wrong_secret_fails(self) -> None:
        with patch.object(settings, "admin_invite_secret", "super-secret-admin-key"):
            wrong = self.client.post(
                "/api/auth/register",
                json={
                    "name": "Wrong Key",
                    "email": "wrongkey@example.com",
                    "password": "Password123!",
                    "role": "admin",
                    "admin_secret": "bad-key",
                },
            )
            self.assertEqual(wrong.status_code, 403)

            valid = self.client.post(
                "/api/auth/register",
                json={
                    "name": "Authorized Admin",
                    "email": "authadmin@example.com",
                    "password": "AdminPassword123!",
                    "role": "admin",
                    "admin_secret": "super-secret-admin-key",
                },
            )
            self.assertEqual(valid.status_code, 201)
            self.assertEqual(valid.json()["user"]["role"], "admin")

    def test_register_duplicate_email_case_insensitive_returns_409(self) -> None:
        payload = {
            "name": "First User",
            "email": "duplicate@example.com",
            "password": "Password123!",
        }
        first = self.client.post("/api/auth/register", json=payload)
        self.assertEqual(first.status_code, 201)

        second = self.client.post(
            "/api/auth/register",
            json={
                "name": "Second User",
                "email": "DUPLICATE@example.com",
                "password": "Password456!",
            },
        )
        self.assertEqual(second.status_code, 409)
        self.assertIn("already", second.json()["detail"].lower())

    def test_register_rejects_short_password_and_invalid_email(self) -> None:
        bad_pw = self.client.post(
            "/api/auth/register",
            json={"name": "Short", "email": "short@example.com", "password": "123"},
        )
        self.assertEqual(bad_pw.status_code, 422)

        bad_email = self.client.post(
            "/api/auth/register",
            json={"name": "BadEmail", "email": "not-an-email", "password": "Password123!"},
        )
        self.assertEqual(bad_email.status_code, 422)

    def test_login_with_valid_credentials_returns_jwt(self) -> None:
        self.client.post(
            "/api/auth/register",
            json={
                "name": "Maya Lin",
                "email": "maya@example.com",
                "password": "MySecretPassword!",
            },
        )
        response = self.client.post(
            "/api/auth/login",
            json={"email": "maya@example.com", "password": "MySecretPassword!"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("access_token", body)
        self.assertEqual(body["user"]["email"], "maya@example.com")

    def test_login_with_wrong_password_or_unknown_email_returns_401(self) -> None:
        self.client.post(
            "/api/auth/register",
            json={
                "name": "Maya Lin",
                "email": "maya@example.com",
                "password": "CorrectPassword123!",
            },
        )
        wrong_pw = self.client.post(
            "/api/auth/login",
            json={"email": "maya@example.com", "password": "WrongPassword!"},
        )
        self.assertEqual(wrong_pw.status_code, 401)

        unknown = self.client.post(
            "/api/auth/login",
            json={"email": "nobody@example.com", "password": "CorrectPassword123!"},
        )
        self.assertEqual(unknown.status_code, 401)

    def test_auth_me_requires_valid_bearer_token(self) -> None:
        no_token = self.client.get("/api/auth/me")
        self.assertEqual(no_token.status_code, 401)

        bad_token = self.client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        )
        self.assertEqual(bad_token.status_code, 401)

        headers, _ = self.register_and_get_headers(email="verified@example.com")
        valid = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(valid.status_code, 200)
        self.assertEqual(valid.json()["email"], "verified@example.com")

    def test_expired_and_tampered_jwt_tokens_are_rejected(self) -> None:
        expired = create_access_token(
            subject=1,
            email="expired@example.com",
            role="user",
            expires_minutes=-5,
        )
        with self.assertRaises(ValueError):
            decode_access_token(expired)

        valid = create_access_token(subject=1, email="ok@example.com", role="user")
        tampered = valid[:-2] + ("AA" if not valid.endswith("AA") else "BB")
        with self.assertRaises(ValueError):
            decode_access_token(tampered)


if __name__ == "__main__":
    unittest.main()
