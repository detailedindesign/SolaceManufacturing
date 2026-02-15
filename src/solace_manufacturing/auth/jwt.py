"""JWT token creation and verification."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt  # noqa: F401 — JWTError re-exported

from solace_manufacturing.core.config import get_settings

ALGORITHM = "HS256"


def create_access_token(user_id: str, role: str, username: str) -> tuple[str, datetime]:
    """Create a signed JWT access token.

    Returns
    -------
    tuple[str, datetime]
        The encoded JWT string and the expiration datetime (UTC).
    """
    settings = get_settings()
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.token_expiry_minutes)
    payload = {
        "sub": user_id,
        "role": role,
        "username": username,
        "exp": expires,
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)
    return token, expires


def decode_token(token: str) -> dict[str, Any]:
    """Decode and verify a JWT access token.

    Raises
    ------
    jose.JWTError
        If the token is invalid or expired.
    """
    settings = get_settings()
    return dict(jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM]))
