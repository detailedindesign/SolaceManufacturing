"""Pydantic v2 schemas for authentication and authorization."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - needed at runtime by Pydantic

from pydantic import BaseModel, ConfigDict


class UserCreate(BaseModel):
    """Schema for creating a new user."""

    username: str
    email: str
    password: str
    role: str = "viewer"


class UserLogin(BaseModel):
    """Schema for user login."""

    username: str
    password: str


class TokenResponse(BaseModel):
    """Schema for JWT token response."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserProfile(BaseModel):
    """Schema for user profile (public-safe representation)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class APITokenCreate(BaseModel):
    """Schema for creating a new API token."""

    name: str
    scopes: str = "*"
    expires_in_days: int | None = None


class APITokenResponse(BaseModel):
    """Schema for API token response. ``token`` is only populated on creation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    scopes: str
    expires_at: datetime | None
    created_at: datetime
    token: str | None = None
