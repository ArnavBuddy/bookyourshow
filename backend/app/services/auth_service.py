"""Authentication business logic."""

import hmac
from typing import Any

from fastapi import HTTPException, status

from app.config import settings
from app.repositories.user_repo import UserRepository
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse
from app.security import create_access_token, hash_password, verify_password


class AuthService:
    """Handles user registration, RBAC role guards, credential verification, and token issuance."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    @staticmethod
    def _build_auth_response(user: dict[str, Any]) -> AuthResponse:
        public_user = UserResponse(
            id=user["id"],
            name=user["name"],
            email=user["email"],
            role=user["role"],
            created_at=user["created_at"],
        )
        token = create_access_token(
            subject=public_user.id,
            email=public_user.email,
            role=public_user.role,
        )
        return AuthResponse(access_token=token, user=public_user)

    @staticmethod
    def _resolve_registration_role(payload: RegisterRequest) -> str:
        """Assign 'user' by default and restrict 'admin' creation to valid invite secrets."""
        if payload.role != "admin":
            return "user"

        configured_secret = settings.admin_invite_secret
        provided_secret = payload.admin_secret or ""
        if not configured_secret or not hmac.compare_digest(provided_secret, configured_secret):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin registration is restricted. Public registration only creates standard user accounts.",
            )
        return "admin"

    def register(self, payload: RegisterRequest) -> AuthResponse:
        assigned_role = self._resolve_registration_role(payload)

        if self.user_repo.find_by_email(payload.email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        password_hash = hash_password(payload.password)
        user = self.user_repo.create(
            name=payload.name,
            email=payload.email,
            password_hash=password_hash,
            role=assigned_role,
        )
        return self._build_auth_response(user)

    def login(self, payload: LoginRequest) -> AuthResponse:
        user_record = self.user_repo.find_by_email(payload.email)
        if user_record is None or not verify_password(payload.password, user_record["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        return self._build_auth_response(user_record)
