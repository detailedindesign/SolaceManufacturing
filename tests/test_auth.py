"""Tests for auth module — authentication, JWT, API tokens, and RBAC."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from solace_manufacturing.auth.models import User
from solace_manufacturing.auth.passwords import hash_password, verify_password
from solace_manufacturing.auth.schemas import (
    APITokenCreate,
    APITokenResponse,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserProfile,
)
from solace_manufacturing.auth.service import AuthService
from solace_manufacturing.core.config import Settings
from solace_manufacturing.core.database import init_db

# =====================================================================
# Helpers
# =====================================================================


@pytest.fixture
def auth_db(tmp_config, monkeypatch):
    """Set up a temporary database with auth tables and required env vars."""
    monkeypatch.setenv("SOLACE_SECRET_KEY", "test-secret-key-for-unit-tests")
    monkeypatch.setenv("SOLACE_AUTH_ENABLED", "true")
    monkeypatch.setenv("SOLACE_TOKEN_EXPIRY_MINUTES", "60")
    init_db()
    return tmp_config


@pytest.fixture
def auth_service(auth_db) -> AuthService:
    """Return an AuthService instance with a ready database."""
    return AuthService()


@pytest.fixture
def sample_user(auth_service) -> UserProfile:
    """Register and return a sample user."""
    data = UserCreate(
        username="testuser",
        email="test@example.com",
        password="SecurePass123!",
        role="engineer",
    )
    return auth_service.register_user(data)


@pytest.fixture
def admin_user(auth_service) -> UserProfile:
    """Register and return an admin user."""
    data = UserCreate(
        username="adminuser",
        email="admin@example.com",
        password="AdminPass123!",
        role="admin",
    )
    return auth_service.register_user(data)


# =====================================================================
# Password hashing and verification
# =====================================================================


class TestPasswords:
    """Test password hashing and verification utilities."""

    def test_hash_password_returns_string(self):
        hashed = hash_password("my_password")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_hash_password_not_plain(self):
        hashed = hash_password("my_password")
        assert hashed != "my_password"

    def test_verify_correct_password(self):
        hashed = hash_password("my_password")
        assert verify_password("my_password", hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("my_password")
        assert verify_password("wrong_password", hashed) is False

    def test_different_hashes_for_same_password(self):
        """bcrypt uses random salt, so two hashes of the same password differ."""
        h1 = hash_password("same_password")
        h2 = hash_password("same_password")
        assert h1 != h2
        assert verify_password("same_password", h1)
        assert verify_password("same_password", h2)


# =====================================================================
# JWT token creation and decoding
# =====================================================================


class TestJWT:
    """Test JWT token creation and decoding."""

    def test_create_and_decode_token(self, auth_db, monkeypatch):
        from solace_manufacturing.auth.jwt import create_access_token, decode_token

        token, expires = create_access_token(user_id="user123", role="admin", username="johndoe")
        assert isinstance(token, str)
        assert len(token) > 0
        assert isinstance(expires, datetime)

        payload = decode_token(token)
        assert payload["sub"] == "user123"
        assert payload["role"] == "admin"
        assert payload["username"] == "johndoe"

    def test_token_has_expiry(self, auth_db):
        from solace_manufacturing.auth.jwt import create_access_token, decode_token

        token, expires = create_access_token(user_id="user123", role="viewer", username="jane")
        payload = decode_token(token)
        assert "exp" in payload

    def test_decode_invalid_token_raises(self, auth_db):
        from jose import JWTError

        from solace_manufacturing.auth.jwt import decode_token

        with pytest.raises(JWTError):
            decode_token("invalid.token.value")

    def test_token_expiry_matches_settings(self, auth_db, monkeypatch):
        from solace_manufacturing.auth.jwt import create_access_token

        monkeypatch.setenv("SOLACE_TOKEN_EXPIRY_MINUTES", "30")
        _, expires = create_access_token(user_id="user1", role="viewer", username="test")
        now = datetime.now(timezone.utc)
        delta = (expires - now).total_seconds()
        # Should be close to 30 minutes (1800 seconds), allow 10s tolerance
        assert 1780 < delta < 1810


# =====================================================================
# User registration
# =====================================================================


class TestUserRegistration:
    """Test user registration flow."""

    def test_register_user_happy_path(self, auth_service):
        data = UserCreate(
            username="newuser",
            email="new@example.com",
            password="Passw0rd!",
            role="viewer",
        )
        profile = auth_service.register_user(data)
        assert isinstance(profile, UserProfile)
        assert profile.username == "newuser"
        assert profile.email == "new@example.com"
        assert profile.role == "viewer"
        assert profile.is_active is True
        assert isinstance(profile.id, str)
        assert len(profile.id) == 32

    def test_register_user_default_role(self, auth_service):
        data = UserCreate(
            username="defaultrole",
            email="default@example.com",
            password="Passw0rd!",
        )
        profile = auth_service.register_user(data)
        assert profile.role == "viewer"

    def test_duplicate_username_raises(self, auth_service, sample_user):
        data = UserCreate(
            username="testuser",  # same as sample_user
            email="different@example.com",
            password="AnotherPass1!",
        )
        with pytest.raises(ValueError, match="already exists"):
            auth_service.register_user(data)

    def test_duplicate_email_raises(self, auth_service, sample_user):
        data = UserCreate(
            username="differentuser",
            email="test@example.com",  # same as sample_user
            password="AnotherPass1!",
        )
        with pytest.raises(ValueError, match="already exists"):
            auth_service.register_user(data)

    def test_register_multiple_users(self, auth_service):
        for i in range(5):
            data = UserCreate(
                username=f"user{i}",
                email=f"user{i}@example.com",
                password=f"Pass{i}word!",
                role="viewer",
            )
            profile = auth_service.register_user(data)
            assert profile.username == f"user{i}"


# =====================================================================
# User authentication
# =====================================================================


class TestAuthentication:
    """Test user authentication flow."""

    def test_authenticate_correct_password(self, auth_service, sample_user):
        data = UserLogin(username="testuser", password="SecurePass123!")
        response = auth_service.authenticate(data)
        assert isinstance(response, TokenResponse)
        assert response.token_type == "bearer"
        assert isinstance(response.access_token, str)
        assert len(response.access_token) > 0
        assert response.expires_in > 0

    def test_authenticate_wrong_password_raises(self, auth_service, sample_user):
        data = UserLogin(username="testuser", password="WrongPassword!")
        with pytest.raises(ValueError, match="Invalid username or password"):
            auth_service.authenticate(data)

    def test_authenticate_nonexistent_user_raises(self, auth_service):
        data = UserLogin(username="nosuchuser", password="whatever")
        with pytest.raises(ValueError, match="Invalid username or password"):
            auth_service.authenticate(data)

    def test_authenticate_returns_valid_jwt(self, auth_service, sample_user):
        from solace_manufacturing.auth.jwt import decode_token

        data = UserLogin(username="testuser", password="SecurePass123!")
        response = auth_service.authenticate(data)

        payload = decode_token(response.access_token)
        assert payload["sub"] == sample_user.id
        assert payload["role"] == "engineer"
        assert payload["username"] == "testuser"


# =====================================================================
# User lookups
# =====================================================================


class TestUserLookups:
    """Test user lookup methods."""

    def test_get_user_by_id(self, auth_service, sample_user):
        profile = auth_service.get_user_by_id(sample_user.id)
        assert profile is not None
        assert profile.username == "testuser"
        assert profile.email == "test@example.com"

    def test_get_user_by_id_not_found(self, auth_service):
        profile = auth_service.get_user_by_id("nonexistent_id_00000000")
        assert profile is None

    def test_get_user_by_username(self, auth_service, sample_user):
        user = auth_service.get_user_by_username("testuser")
        assert user is not None
        assert isinstance(user, User)
        assert user.username == "testuser"

    def test_get_user_by_username_not_found(self, auth_service):
        user = auth_service.get_user_by_username("noone")
        assert user is None


# =====================================================================
# API tokens
# =====================================================================


class TestAPITokens:
    """Test API token creation, listing, verification, and revocation."""

    def test_create_api_token(self, auth_service, sample_user):
        data = APITokenCreate(name="My CI token", scopes="read,write")
        response = auth_service.create_api_token(sample_user.id, data)
        assert isinstance(response, APITokenResponse)
        assert response.name == "My CI token"
        assert response.scopes == "read,write"
        assert response.token is not None  # shown on creation
        assert len(response.token) > 0
        assert isinstance(response.id, str)

    def test_create_api_token_default_scopes(self, auth_service, sample_user):
        data = APITokenCreate(name="Default scopes")
        response = auth_service.create_api_token(sample_user.id, data)
        assert response.scopes == "*"

    def test_create_api_token_with_expiry(self, auth_service, sample_user):
        data = APITokenCreate(name="Expiring token", expires_in_days=30)
        response = auth_service.create_api_token(sample_user.id, data)
        assert response.expires_at is not None

    def test_create_api_token_no_expiry(self, auth_service, sample_user):
        data = APITokenCreate(name="No expiry")
        response = auth_service.create_api_token(sample_user.id, data)
        assert response.expires_at is None

    def test_verify_api_token(self, auth_service, sample_user):
        data = APITokenCreate(name="Verify me")
        response = auth_service.create_api_token(sample_user.id, data)

        user = auth_service.verify_api_token(response.token)
        assert user is not None
        assert user.username == "testuser"

    def test_verify_invalid_api_token(self, auth_service):
        user = auth_service.verify_api_token("completely-bogus-token")
        assert user is None

    def test_list_api_tokens(self, auth_service, sample_user):
        # Create multiple tokens
        for i in range(3):
            data = APITokenCreate(name=f"Token {i}")
            auth_service.create_api_token(sample_user.id, data)

        tokens = auth_service.list_api_tokens(sample_user.id)
        assert len(tokens) == 3
        # Token values should NOT be returned in list
        for t in tokens:
            assert t.token is None

    def test_revoke_api_token(self, auth_service, sample_user):
        data = APITokenCreate(name="To be revoked")
        response = auth_service.create_api_token(sample_user.id, data)
        raw_token = response.token

        # Revoke
        result = auth_service.revoke_api_token(response.id, sample_user.id)
        assert result is True

        # Verify it no longer works
        user = auth_service.verify_api_token(raw_token)
        assert user is None

    def test_revoke_nonexistent_token(self, auth_service, sample_user):
        result = auth_service.revoke_api_token("nonexistent_id", sample_user.id)
        assert result is False

    def test_revoke_token_wrong_user(self, auth_service, sample_user, admin_user):
        data = APITokenCreate(name="Owner token")
        response = auth_service.create_api_token(sample_user.id, data)

        # Admin tries to revoke sample_user's token
        result = auth_service.revoke_api_token(response.id, admin_user.id)
        assert result is False

    def test_revoked_token_not_in_list(self, auth_service, sample_user):
        data = APITokenCreate(name="Revoked token")
        response = auth_service.create_api_token(sample_user.id, data)
        auth_service.revoke_api_token(response.id, sample_user.id)

        tokens = auth_service.list_api_tokens(sample_user.id)
        assert all(t.id != response.id for t in tokens)


# =====================================================================
# UserProfile schema serialization
# =====================================================================


class TestUserProfileSchema:
    """Test UserProfile Pydantic schema."""

    def test_user_profile_serialization(self, sample_user):
        data = sample_user.model_dump()
        assert "id" in data
        assert "username" in data
        assert "email" in data
        assert "role" in data
        assert "is_active" in data
        assert "created_at" in data
        # Ensure no password field leaks
        assert "password" not in data
        assert "hashed_password" not in data

    def test_user_profile_json_roundtrip(self, sample_user):
        json_str = sample_user.model_dump_json()
        restored = UserProfile.model_validate_json(json_str)
        assert restored.id == sample_user.id
        assert restored.username == sample_user.username
        assert restored.email == sample_user.email
        assert restored.role == sample_user.role

    def test_user_profile_from_attributes(self, auth_db):
        """Test that UserProfile can be created from ORM model attributes."""
        svc = AuthService()
        data = UserCreate(
            username="ormtest",
            email="orm@example.com",
            password="Pass123!",
            role="inspector",
        )
        svc.register_user(data)
        user = svc.get_user_by_username("ormtest")
        assert user is not None
        profile = UserProfile.model_validate(user, from_attributes=True)
        assert profile.username == "ormtest"
        assert profile.role == "inspector"


# =====================================================================
# Role checking
# =====================================================================


class TestRoleChecking:
    """Test the require_role dependency factory logic."""

    @pytest.mark.asyncio
    async def test_admin_can_access_admin_route(self, auth_db, admin_user):
        from solace_manufacturing.auth.dependencies import require_role

        checker = require_role("admin")
        result = await checker(admin_user)
        assert result is not None
        assert result.role == "admin"

    @pytest.mark.asyncio
    async def test_viewer_cannot_access_admin_route(self, auth_db):
        from fastapi import HTTPException

        from solace_manufacturing.auth.dependencies import require_role

        svc = AuthService()
        viewer_data = UserCreate(
            username="vieweruser",
            email="viewer@example.com",
            password="ViewPass1!",
            role="viewer",
        )
        viewer_profile = svc.register_user(viewer_data)

        checker = require_role("admin")
        with pytest.raises(HTTPException) as exc_info:
            await checker(viewer_profile)
        assert exc_info.value.status_code == 403
        assert "Insufficient permissions" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_engineer_can_access_engineer_or_admin_route(self, auth_db, sample_user):
        from solace_manufacturing.auth.dependencies import require_role

        checker = require_role("admin", "engineer")
        result = await checker(sample_user)
        assert result is not None
        assert result.role == "engineer"

    @pytest.mark.asyncio
    async def test_auth_disabled_returns_none(self, auth_db, monkeypatch):
        from solace_manufacturing.auth.dependencies import require_role

        # With auth disabled, checker should return None (no user)
        checker = require_role("admin")
        result = await checker(None)
        assert result is None


# =====================================================================
# User count utility
# =====================================================================


class TestUserCount:
    """Test the user count utility method."""

    def test_user_count_starts_at_zero(self, auth_service):
        assert auth_service.user_count() == 0

    def test_user_count_increments(self, auth_service, sample_user):
        assert auth_service.user_count() == 1

    def test_user_count_multiple(self, auth_service, sample_user, admin_user):
        assert auth_service.user_count() == 2


# =====================================================================
# Config auth settings
# =====================================================================


class TestAuthConfigSettings:
    """Test that auth-related settings are properly loaded."""

    def test_default_secret_key(self, tmp_config):
        settings = Settings()
        assert settings.secret_key == "change-me-in-production"

    def test_default_auth_disabled(self, tmp_config):
        settings = Settings()
        assert settings.auth_enabled is False

    def test_default_token_expiry(self, tmp_config):
        settings = Settings()
        assert settings.token_expiry_minutes == 480

    def test_override_secret_key(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_SECRET_KEY", "my-super-secret")
        settings = Settings()
        assert settings.secret_key == "my-super-secret"

    def test_override_auth_enabled(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_AUTH_ENABLED", "true")
        settings = Settings()
        assert settings.auth_enabled is True

    def test_override_token_expiry(self, tmp_config, monkeypatch):
        monkeypatch.setenv("SOLACE_TOKEN_EXPIRY_MINUTES", "120")
        settings = Settings()
        assert settings.token_expiry_minutes == 120
