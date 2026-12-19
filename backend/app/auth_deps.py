"""
NeuroRecovery Lab - Authentication Dependencies (Batch 04)
FastAPI dependency injection utilities for extracting and verifying the authenticated user.
"""

from typing import Optional
from fastapi import Request, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.services.auth_service import get_user_from_session_token


def get_session_token_from_request(request: Request) -> Optional[str]:
    """
    Extracts the session token from HttpOnly cookie or Authorization Bearer header.
    Cookie takes precedence for browser security.
    """
    # 1. Primary: HttpOnly Session Cookie
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if token:
        return token

    # 2. Secondary: Bearer Header (for CLI or headless automated testing)
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header[7:].strip()

    return None


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> User:
    """
    Enforces authentication on protected routes.
    Raises 401 UNAUTHENTICATED if the session token is missing, expired, or invalid.
    """
    token = get_session_token_from_request(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "UNAUTHENTICATED",
                "message": "Authentication required. Please sign in with Google to access this resource.",
            }
        )

    user = get_user_from_session_token(db, token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "SESSION_EXPIRED",
                "message": "Your session has expired or is invalid. Please sign in again.",
            }
        )

    return user


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Extracts the authenticated user if a valid session exists; returns None otherwise.
    Useful for routes accessible to both public and authenticated users.
    """
    token = get_session_token_from_request(request)
    if not token:
        return None
    return get_user_from_session_token(db, token)
