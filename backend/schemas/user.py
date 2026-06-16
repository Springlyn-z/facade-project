"""
Pydantic schemas -- user registration, login, and token response.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


# ── Request ──────────────────────────────────────────────────────────────


class UserCreate(BaseModel):
    """Registration request."""

    username: str = Field(..., min_length=3, max_length=50, description="Username")
    email: EmailStr = Field(..., description="Email address")
    password: str = Field(..., min_length=6, max_length=128, description="Plaintext password")


class UserLogin(BaseModel):
    """Login request."""

    username: str = Field(..., description="Username")
    password: str = Field(..., description="Plaintext password")


# ── Response ──────────────────────────────────────────────────────────────


class UserOut(BaseModel):
    """User information (password excluded)."""

    id: int
    username: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """JWT payload (internal use)."""

    sub: int  # user id
    exp: int | None = None
