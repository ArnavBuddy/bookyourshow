"""Authentication business logic."""

from fastapi import HTTPException, status

from app.repositories.user_repo import UserRepository
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse
from app.security import create_access_token, hash_password, verify_password


class AuthService:
    """Handles user registration, credential verification, and token issuance."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def register(self, payload: RegisterRequest) -> AuthResponse:
        existing = self.user_repo.find_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        password_hash = hash_password(payload.password)
        user = self.user_repo.create(
            name=payload.name,
            email=payload.email,
            password_hash=password_hash,
            role=payload.role,
        )
        token = create_access_token(
            subject=user["id"],
            email=user["email"],
            role=user["role"],
        )
        return AuthResponse(access_token=token, user=UserResponse(**user))

    def login(self, payload: LoginRequest) -> AuthResponse:
        user_record = self.user_repo.find_by_email(payload.email)
        if user_record is None or not verify_password(payload.password, user_record["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        public_user = {
            "id": user_record["id"],
            "name": user_record["name"],
            "email": user_record["email"],
            "role": user_record["role"],
            "created_at": user_record["created_at"],
        }
        token = create_access_token(
            subject=public_user["id"],
            email=public_user["email"],
            role=public_user["role"],
        )
        return AuthResponse(access_token=token, user=UserResponse(**public_user))
