"""Authentication service — orchestrates user management, JWT and API tokens."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError

from solace_manufacturing.auth.jwt import create_access_token
from solace_manufacturing.auth.models import APIToken, User
from solace_manufacturing.auth.passwords import hash_password, verify_password
from solace_manufacturing.auth.schemas import (
    APITokenCreate,
    APITokenResponse,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserProfile,
)
from solace_manufacturing.core.database import get_session


def _hash_raw_token(raw_token: str) -> str:
    """SHA-256 hash a raw API token for storage."""
    return hashlib.sha256(raw_token.encode()).hexdigest()


class AuthService:
    """High-level service for authentication and authorization.

    All database access goes through ``get_session()`` context manager so
    callers never touch SQLAlchemy directly.
    """

    # ------------------------------------------------------------------
    # User registration
    # ------------------------------------------------------------------

    def register_user(self, data: UserCreate) -> UserProfile:
        """Register a new user.

        Parameters
        ----------
        data:
            User creation payload containing username, email, password, and role.

        Returns
        -------
        UserProfile
            The newly created user profile.

        Raises
        ------
        ValueError
            If the username or email already exists.
        """
        hashed = hash_password(data.password)

        with get_session() as session:
            user = User(
                username=data.username,
                email=data.email,
                hashed_password=hashed,
                role=data.role,
            )
            session.add(user)
            try:
                session.flush()
            except IntegrityError:
                raise ValueError(
                    f"User with username '{data.username}' or email '{data.email}' already exists."
                ) from None
            profile = UserProfile(
                id=user.id,
                username=user.username,
                email=user.email,
                role=user.role,
                is_active=user.is_active,
                created_at=user.created_at,
            )

        return profile

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def authenticate(self, data: UserLogin) -> TokenResponse:
        """Authenticate a user and return a JWT token.

        Parameters
        ----------
        data:
            Login payload containing username and password.

        Returns
        -------
        TokenResponse
            JWT access token, token type, and expiry in seconds.

        Raises
        ------
        ValueError
            If the username does not exist or the password is incorrect.
        """
        with get_session() as session:
            user = session.query(User).filter(User.username == data.username).first()
            if user is None:
                raise ValueError("Invalid username or password.")
            if not user.is_active:
                raise ValueError("User account is disabled.")
            if not verify_password(data.password, user.hashed_password):
                raise ValueError("Invalid username or password.")

            token, expires = create_access_token(
                user_id=user.id, role=user.role, username=user.username
            )
            now = datetime.now(timezone.utc)
            expires_in = int((expires - now).total_seconds())

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=expires_in,
        )

    # ------------------------------------------------------------------
    # User lookups
    # ------------------------------------------------------------------

    def get_user_by_id(self, user_id: str) -> UserProfile | None:
        """Fetch a user profile by ID. Returns None if not found."""
        with get_session() as session:
            user = session.get(User, user_id)
            if user is None:
                return None
            return UserProfile(
                id=user.id,
                username=user.username,
                email=user.email,
                role=user.role,
                is_active=user.is_active,
                created_at=user.created_at,
            )

    def get_user_by_username(self, username: str) -> User | None:
        """Fetch a User ORM model by username. Internal use only."""
        with get_session() as session:
            user = session.query(User).filter(User.username == username).first()
            return user

    # ------------------------------------------------------------------
    # API tokens
    # ------------------------------------------------------------------

    def create_api_token(self, user_id: str, data: APITokenCreate) -> APITokenResponse:
        """Create a new API token for the given user.

        Parameters
        ----------
        user_id:
            ID of the user who owns this token.
        data:
            Token creation payload with name, scopes, and optional expiry.

        Returns
        -------
        APITokenResponse
            The created token metadata. ``token`` field contains the raw
            token value (only shown once at creation time).
        """
        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_raw_token(raw_token)

        expires_at: datetime | None = None
        if data.expires_in_days is not None:
            expires_at = datetime.now(timezone.utc) + timedelta(days=data.expires_in_days)

        with get_session() as session:
            api_token = APIToken(
                user_id=user_id,
                token_hash=token_hash,
                name=data.name,
                scopes=data.scopes,
                expires_at=expires_at,
            )
            session.add(api_token)
            session.flush()

            response = APITokenResponse(
                id=api_token.id,
                name=api_token.name,
                scopes=api_token.scopes,
                expires_at=api_token.expires_at,
                created_at=api_token.created_at,
                token=raw_token,
            )

        return response

    def list_api_tokens(self, user_id: str) -> list[APITokenResponse]:
        """List all active API tokens for the given user."""
        with get_session() as session:
            tokens = (
                session.query(APIToken)
                .filter(APIToken.user_id == user_id, APIToken.is_active.is_(True))
                .order_by(APIToken.created_at.desc())
                .all()
            )
            return [
                APITokenResponse(
                    id=t.id,
                    name=t.name,
                    scopes=t.scopes,
                    expires_at=t.expires_at,
                    created_at=t.created_at,
                    token=None,
                )
                for t in tokens
            ]

    def revoke_api_token(self, token_id: str, user_id: str) -> bool:
        """Revoke an API token.

        Returns
        -------
        bool
            True if the token was found and revoked, False otherwise.
        """
        with get_session() as session:
            api_token = session.get(APIToken, token_id)
            if api_token is None or api_token.user_id != user_id:
                return False
            api_token.is_active = False
            session.flush()
        return True

    def verify_api_token(self, raw_token: str) -> User | None:
        """Verify a raw API token and return the associated User if valid.

        Returns None if the token is invalid, revoked, or expired.
        """
        token_hash = _hash_raw_token(raw_token)
        now = datetime.now(timezone.utc)

        with get_session() as session:
            api_token = (
                session.query(APIToken)
                .filter(
                    APIToken.token_hash == token_hash,
                    APIToken.is_active.is_(True),
                )
                .first()
            )
            if api_token is None:
                return None
            if api_token.expires_at is not None and api_token.expires_at < now:
                return None

            user = session.get(User, api_token.user_id)
            if user is None or not user.is_active:
                return None
            return user

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def user_count(self) -> int:
        """Return the total number of registered users."""
        with get_session() as session:
            return session.query(User).count()
