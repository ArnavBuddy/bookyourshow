"""Authentication API endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, status

from app.database import Database
from app.dependencies import get_current_user, get_db
from app.repositories.user_repo import UserRepository
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _get_auth_service(db: Database = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    service: AuthService = Depends(_get_auth_service),
) -> AuthResponse:
    """Register a new user account and return a JWT access token."""
    return service.register(payload)


@router.post("/login", response_model=AuthResponse, status_code=status.HTTP_200_OK)
def login(
    payload: LoginRequest,
    service: AuthService = Depends(_get_auth_service),
) -> AuthResponse:
    """Authenticate an existing user and return a JWT access token."""
    return service.login(payload)


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_me(current_user: dict[str, Any] = Depends(get_current_user)) -> UserResponse:
    """Return the profile of the currently authenticated user."""
    return UserResponse(**current_user)
