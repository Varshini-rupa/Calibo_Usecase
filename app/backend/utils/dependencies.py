"""
dependencies.py
─────────────────────────────────────────────────────────────────
FastAPI Dependencies for Authentication

Used to protect API endpoints and extract the current logged-in user.
"""

from fastapi import Depends, HTTPException, Header
from typing import Optional
from app.backend.utils.auth_utils import verify_token
from app.backend.utils.logger import get_logger

logger = get_logger("auth_dependencies")

def get_current_user(authorization: Optional[str] = Header(None)):
    """
    Validates the Bearer token in the Authorization header.
    Returns the user payload (e.g., {"sub": "CUST00001", "role": "customer"}).
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid Authorization header format. Expected 'Bearer <token>'")
    
    token = authorization.split("Bearer ")[1]
    
    try:
        payload = verify_token(token)
        return payload
    except ValueError as e:
        logger.warning(f"Authentication failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid or expired token")
