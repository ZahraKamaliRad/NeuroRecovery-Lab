"""
NeuroRecovery Lab - Authentication Service (Batch 04)
Handles Google OAuth 2.0 / OpenID Connect Authorization Code Flow,
ID Token signature/issuer/audience validation, state CSRF verification,
user upsert by stable google_sub, and server-side session management.
"""

import hmac
import hashlib
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple, Dict, Any
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

from backend.app.config import settings
from backend.app.models.user import User, UserSession

# Google OAuth 2.0 Endpoints
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


def generate_oauth_state() -> str:
    """
    Generates a cryptographically random, timestamped, HMAC-signed OAuth state string
    to protect against CSRF attacks during the authorization code flow.
    """
    ts = str(int(time.time()))
    rand = secrets.token_hex(16)
    message = f"{ts}:{rand}".encode("utf-8")
    signature = hmac.new(
        settings.SESSION_SECRET_KEY.encode("utf-8"),
        message,
        hashlib.sha256
    ).hexdigest()
    return f"{ts}:{rand}:{signature}"


def verify_oauth_state(received_state: str, cookie_state: Optional[str]) -> bool:
    """
    Verifies that the received OAuth state parameter matches the signed state cookie
    and was generated within the last 15 minutes.
    """
    if not received_state or not cookie_state:
        return False

    if not hmac.compare_digest(received_state, cookie_state):
        return False

    parts = received_state.split(":")
    if len(parts) != 3:
        return False

    ts_str, rand, signature = parts
    try:
        ts = int(ts_str)
    except ValueError:
        return False

    # Check 15-minute expiration
    current_time = int(time.time())
    if current_time - ts > 900 or current_time - ts < -60:
        return False

    # Check signature
    expected_msg = f"{ts_str}:{rand}".encode("utf-8")
    expected_sig = hmac.new(
        settings.SESSION_SECRET_KEY.encode("utf-8"),
        expected_msg,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(signature, expected_sig)


def get_google_authorization_url(
    state: str,
    *,
    scopes: Optional[str] = None,
    redirect_uri: Optional[str] = None,
) -> str:
    """
    Builds the Google OAuth 2.0 authorization URL requesting strictly openid, email, profile.
    """
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID or "placeholder-client-id",
        "redirect_uri": redirect_uri or settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": scopes or settings.OAUTH_SCOPES,
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


async def exchange_code_for_tokens(code: str, *, redirect_uri: Optional[str] = None) -> Dict[str, Any]:
    """
    Exchanges the authorization code with Google's token endpoint for id_token and access_token.
    """
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "OAUTH_CONFIG_ERROR",
                "message": "Google OAuth client credentials (GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET) are not configured.",
            }
        )

    data = {
        "code": code,
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": redirect_uri or settings.GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(GOOGLE_TOKEN_URL, data=data)

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "OAUTH_TOKEN_EXCHANGE_FAILED",
                "message": "Google token exchange failed. Please restart authorization.",
            }
        )

    return resp.json()


def validate_google_id_token(id_token_jwt: str) -> Dict[str, Any]:
    """
    Validates Google ID Token signature, issuer, audience, and expiry using Google's trusted library.
    """
    request_adapter = google_requests.Request()
    try:
        claims = id_token.verify_oauth2_token(
            id_token_jwt,
            request_adapter,
            audience=settings.GOOGLE_CLIENT_ID,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_ID_TOKEN",
                "message": f"Google ID Token validation failed: {str(exc)}",
            }
        )

    # Verify issuer strictly
    issuer = claims.get("iss")
    if issuer not in GOOGLE_ISSUERS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "INVALID_ISSUER",
                "message": f"Invalid ID Token issuer: '{issuer}'. Expected one of {GOOGLE_ISSUERS}",
            }
        )

    # Ensure stable Google subject identifier (sub) is present
    if not claims.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "MISSING_SUBJECT",
                "message": "Google ID Token claims do not contain stable subject 'sub'.",
            }
        )

    return claims


def upsert_user_from_google_claims(db: Session, claims: Dict[str, Any]) -> User:
    """
    Creates or updates a local user record using Google's stable subject identifier (sub),
    NOT email alone, ensuring immutable identity tracking across email changes.
    """
    google_sub = claims["sub"]
    email = claims.get("email", "").lower().strip()
    name = claims.get("name") or claims.get("given_name") or email.split("@")[0]
    picture = claims.get("picture")

    # Primary lookup by stable google_sub
    user = db.scalar(select(User).where(User.google_sub == google_sub))

    now = datetime.now(timezone.utc)

    if user:
        # Update mutable profile fields upon subsequent logins
        user.email = email
        user.display_name = name
        if picture:
            user.avatar_url = picture
        user.last_login_at = now
    else:
        # Check if an existing account has this email (e.g. from prior dev seed)
        user_by_email = db.scalar(select(User).where(User.email == email))
        if user_by_email:
            # Associate the stable google_sub with this account
            user_by_email.google_sub = google_sub
            user_by_email.display_name = name
            if picture:
                user_by_email.avatar_url = picture
            user_by_email.last_login_at = now
            user = user_by_email
        else:
            # Create new user
            user = User(
                google_sub=google_sub,
                email=email,
                display_name=name,
                avatar_url=picture,
                role="student",
                is_active=True,
                last_login_at=now,
            )
            db.add(user)

    db.commit()
    db.refresh(user)
    return user


def create_user_session(
    db: Session,
    user: User,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
) -> Tuple[UserSession, str]:
    """
    Creates a secure, server-side user session in PostgreSQL with cryptographically random token.
    """
    raw_token = secrets.token_urlsafe(48)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.SESSION_COOKIE_AGE_SECS)

    session_record = UserSession(
        id=raw_token,
        user_id=user.id,
        expires_at=expires_at,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
    )
    db.add(session_record)
    db.commit()
    db.refresh(session_record)

    return session_record, raw_token


def get_user_from_session_token(db: Session, session_token: Optional[str]) -> Optional[User]:
    """
    Retrieves the authenticated active user associated with a session token.
    Returns None if missing, expired, or deactivated.
    """
    if not session_token:
        return None

    session_record = db.scalar(
        select(UserSession).where(UserSession.id == session_token)
    )

    if not session_record:
        return None

    # Verify expiration (handle both naive and aware datetimes)
    now = datetime.now(timezone.utc)
    exp = session_record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    if exp < now:
        # Session expired: clean up
        db.delete(session_record)
        db.commit()
        return None

    user = db.scalar(select(User).where(User.id == session_record.user_id))
    if not user or not user.is_active:
        return None

    return user


def revoke_session(db: Session, session_token: Optional[str]) -> bool:
    """
    Revokes and deletes an active session from the database.
    """
    if not session_token:
        return False

    session_record = db.scalar(
        select(UserSession).where(UserSession.id == session_token)
    )
    if session_record:
        db.delete(session_record)
        db.commit()
        return True
    return False
