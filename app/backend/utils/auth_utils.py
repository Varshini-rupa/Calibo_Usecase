"""
auth_utils.py
─────────────────────────────────────────────────────────────────
Authentication Utilities

- JWT token creation & verification (python-jose + HS256)
- Bcrypt password hashing & verification (passlib)
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

import bcrypt
from jose import JWTError, jwt
from app.backend.utils.logger import get_logger

logger = get_logger("auth_utils")

# ── Config ────────────────────────────────────────────────────────
SECRET_KEY       = os.getenv("JWT_SECRET_KEY", "hdfc-ergo-xai-secret-2026-change-in-prod")
ALGORITHM        = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480   # 8 hours

# ── Password Helpers ──────────────────────────────────────────────
def hash_password(plain_password: str) -> str:
    """Returns bcrypt hash of a plain password."""
    return bcrypt.hashpw(plain_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against its bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False


# ── JWT Helpers ───────────────────────────────────────────────────
def create_access_token(data: Dict[str, Any],
                        expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> Dict[str, Any]:
    """
    Decodes and verifies a JWT token.
    Returns the payload dict or raises ValueError on failure.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("sub") is None:
            raise ValueError("Token missing subject claim.")
        return payload
    except JWTError as e:
        raise ValueError(f"Invalid or expired token: {str(e)}")
