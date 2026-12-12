"""Authentication request and response schemas."""

import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class RegisterRequest(BaseModel):
    """Payload for POST /api/auth/register."""

    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["user", "admin"] = "user"
    admin_secret: Optional[str] = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name cannot be empty")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Please provide a valid email address")
        return cleaned


class LoginRequest(BaseModel):
    """Payload for POST /api/auth/login."""

    email: str
    password: str = Field(..., min_length=1)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    """Public user representation without sensitive fields."""

    id: int
    name: str
    email: str
    role: Literal["user", "admin"]
    created_at: str


class AuthResponse(BaseModel):
    """Authentication response containing JWT token and user profile."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
