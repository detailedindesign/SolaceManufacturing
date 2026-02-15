"""Simple password hashing module using passlib + bcrypt."""

from __future__ import annotations

from passlib.context import CryptContext

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plain-text password and return the bcrypt hash."""
    return str(_pwd_context.hash(password))


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    return bool(_pwd_context.verify(plain, hashed))
