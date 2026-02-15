"""FastAPI router with authentication endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from solace_manufacturing.auth.dependencies import get_current_user
from solace_manufacturing.auth.schemas import (
    APITokenCreate,
    APITokenResponse,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserProfile,
)
from solace_manufacturing.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


@router.post("/register", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
async def register(
    data: UserCreate,
    current_user: UserProfile | None = Depends(get_current_user),
) -> UserProfile:
    """Register a new user.

    When authentication is enabled only admins can create users, **unless**
    no users exist yet (bootstrap scenario).
    """
    svc = AuthService()

    # If auth is enabled and users already exist, require admin role
    if current_user is not None and current_user.role != "admin" and svc.user_count() > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can register new users.",
        )

    try:
        profile = svc.register_user(data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return profile


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin) -> TokenResponse:
    """Authenticate and return a JWT access token."""
    svc = AuthService()
    try:
        return svc.authenticate(data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


# ---------------------------------------------------------------------------
# Current user profile
# ---------------------------------------------------------------------------


@router.get("/me", response_model=UserProfile)
async def me(
    current_user: UserProfile | None = Depends(get_current_user),
) -> UserProfile | dict[str, Any]:
    """Return the profile of the currently authenticated user."""
    if current_user is None:
        # Auth disabled — return a placeholder profile
        return {
            "id": "anonymous",
            "username": "anonymous",
            "email": "",
            "role": "admin",
            "is_active": True,
            "created_at": "2000-01-01T00:00:00+00:00",
        }
    return current_user


# ---------------------------------------------------------------------------
# API tokens
# ---------------------------------------------------------------------------


@router.post("/tokens", response_model=APITokenResponse, status_code=status.HTTP_201_CREATED)
async def create_token(
    data: APITokenCreate,
    current_user: UserProfile | None = Depends(get_current_user),
) -> APITokenResponse:
    """Create a new API token for the current user."""
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to create API tokens.",
        )
    svc = AuthService()
    return svc.create_api_token(current_user.id, data)


@router.get("/tokens", response_model=list[APITokenResponse])
async def list_tokens(
    current_user: UserProfile | None = Depends(get_current_user),
) -> list[APITokenResponse]:
    """List the current user's API tokens."""
    if current_user is None:
        return []
    svc = AuthService()
    return svc.list_api_tokens(current_user.id)


@router.delete("/tokens/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_token(
    token_id: str,
    current_user: UserProfile | None = Depends(get_current_user),
) -> None:
    """Revoke an API token."""
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to revoke API tokens.",
        )
    svc = AuthService()
    revoked = svc.revoke_api_token(token_id, current_user.id)
    if not revoked:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found.",
        )
