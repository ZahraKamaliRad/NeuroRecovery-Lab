"""
NeuroRecovery Lab - Google Authentication Router (Batch 04)
Implements:
- GET  /api/auth/login
- GET  /api/auth/callback
- GET  /api/auth/me
- POST /api/auth/logout
- POST /api/auth/dev-login (development-only fallback for offline testing)
"""

from typing import Optional
from fastapi import APIRouter, Depends, Request, Response, HTTPException, status, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.schemas.auth import UserResponse, AuthSessionInfo, LoginUrlResponse, DevLoginRequest
from backend.app.schemas.common import ErrorResponse
from backend.app.auth_deps import get_current_user, get_session_token_from_request
from backend.app.services.auth_service import (
    generate_oauth_state,
    verify_oauth_state,
    get_google_authorization_url,
    exchange_code_for_tokens,
    validate_google_id_token,
    upsert_user_from_google_claims,
    create_user_session,
    revoke_session,
    get_user_from_session_token,
)
from backend.app.services.audit_service import record_event

router = APIRouter(prefix="/auth", tags=["Google Authentication"])


@router.get(
    "/login",
    summary="Initiate Google OAuth 2.0 Sign-In",
    description="Generates a cryptographically random, signed CSRF state cookie and redirects the browser to Google's OpenID Connect consent screen."
)
def login(
    request: Request,
    response: Response,
    redirect_browser: bool = Query(default=True, description="Whether to return a 307 redirect or JSON with authorization_url")
):
    state = generate_oauth_state()
    auth_url = get_google_authorization_url(state)

    # In development or when cookies can be sent via localhost
    is_secure = (settings.APP_ENV != "development")

    if redirect_browser:
        redirect_res = RedirectResponse(url=auth_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
        redirect_res.set_cookie(
            key=settings.OAUTH_STATE_COOKIE_NAME,
            value=state,
            httponly=True,
            samesite="lax",
            secure=is_secure,
            max_age=900,  # 15 minutes
            path="/",
        )
        return redirect_res

    # For API discovery or programmatic clients
    response.set_cookie(
        key=settings.OAUTH_STATE_COOKIE_NAME,
        value=state,
        httponly=True,
        samesite="lax",
        secure=is_secure,
        max_age=900,
        path="/",
    )
    return LoginUrlResponse(
        authorization_url=auth_url,
        scopes=settings.OAUTH_SCOPES,
        state=state,
    )


@router.get(
    "/callback",
    summary="Google OAuth 2.0 Callback",
    description="Validates state CSRF token, exchanges authorization code for tokens, validates Google ID Token, upserts user via stable Google sub, and sets HttpOnly session cookie."
)
async def auth_callback(
    request: Request,
    code: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    error: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    if error:
        redirect_error = f"{settings.FRONTEND_URL}?auth_error={error}"
        return RedirectResponse(url=redirect_error, status_code=status.HTTP_302_FOUND)

    if not code or not state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "MISSING_OAUTH_PARAMS",
                "message": "Both 'code' and 'state' query parameters are required for OAuth callback.",
            }
        )

    # 1. Verify CSRF State
    cookie_state = request.cookies.get(settings.OAUTH_STATE_COOKIE_NAME)
    if not verify_oauth_state(state, cookie_state):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "CSRF_STATE_MISMATCH",
                "message": "OAuth state validation failed. The request may have been tampered with or expired. Please sign in again.",
            }
        )

    # 2. Exchange authorization code with Google for tokens
    tokens = await exchange_code_for_tokens(code)
    id_token_jwt = tokens.get("id_token")
    if not id_token_jwt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "MISSING_ID_TOKEN",
                "message": "Google token response did not contain 'id_token'.",
            }
        )

    # 3. Validate Google ID Token (signature, issuer, audience, expiry)
    claims = validate_google_id_token(id_token_jwt)

    # 4. Upsert user by stable google_sub
    user = upsert_user_from_google_claims(db, claims)

    # 5. Create server session
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    _, raw_token = create_user_session(db, user=user, ip_address=ip, user_agent=ua)
    record_event(db, event_type="sign_in", user_id=user.id, metadata={"auth_method": "google"})

    # 6. Issue secure HttpOnly session cookie and redirect to frontend
    is_secure = (settings.APP_ENV != "development")
    redirect_target = f"{settings.FRONTEND_URL}?auth_success=true"

    redirect_res = RedirectResponse(url=redirect_target, status_code=status.HTTP_302_FOUND)
    redirect_res.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=is_secure,
        max_age=settings.SESSION_COOKIE_AGE_SECS,
        path="/",
    )
    # Clear the temporary oauth state cookie
    redirect_res.delete_cookie(key=settings.OAUTH_STATE_COOKIE_NAME, path="/")

    return redirect_res


@router.get(
    "/me",
    response_model=UserResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthenticated"},
    },
    summary="Inspect Current Session Profile",
    description="Returns identity and role metadata for the currently authenticated user from their backend-managed HttpOnly session cookie."
)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
):
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    summary="Sign Out",
    description="Revokes the server-side user session from PostgreSQL and instructs browser to delete the HttpOnly session cookie."
)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    token = get_session_token_from_request(request)
    if token:
        user = get_user_from_session_token(db, token)
        if user:
            record_event(db, event_type="sign_out", user_id=user.id, metadata={"auth_method": "google_or_dev"})
        revoke_session(db, token)

    response.delete_cookie(key=settings.SESSION_COOKIE_NAME, path="/")
    return {"status": "logged_out", "message": "Session successfully terminated."}


@router.post(
    "/dev-login",
    response_model=UserResponse,
    summary="Development Mock Sign-In (Local Dev Only)",
    description="Provides an authenticated session for local development and testing without requiring live Google Cloud OAuth credentials."
)
def dev_login(
    payload: DevLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    # Only allowed in development environments
    if settings.APP_ENV == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "DEV_LOGIN_DISABLED",
                "message": "Dev login endpoint is strictly disabled in production environments.",
            }
        )

    # Create mock Google claims with deterministic stable sub
    stable_sub = f"google-dev-sub-{payload.email.lower()}"
    claims = {
        "sub": stable_sub,
        "email": payload.email,
        "name": payload.name,
        "picture": payload.avatar_url or f"https://api.dicebear.com/7.x/initials/svg?seed={payload.name}",
    }

    user = upsert_user_from_google_claims(db, claims)
    user.role = payload.role
    db.commit()
    db.refresh(user)

    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    _, raw_token = create_user_session(db, user=user, ip_address=ip, user_agent=ua)
    record_event(db, event_type="sign_in", user_id=user.id, metadata={"auth_method": "dev"})

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        secure=(settings.APP_ENV != "development"),
        max_age=settings.SESSION_COOKIE_AGE_SECS,
        path="/",
    )

    return UserResponse.model_validate(user)
