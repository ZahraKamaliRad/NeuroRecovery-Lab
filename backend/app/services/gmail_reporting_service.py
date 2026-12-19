"""Opt-in Gmail API sender. It only sends minimal reports and never reads mail."""

from __future__ import annotations

import base64
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any

import httpx
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.models.audit import GmailReportConsent

GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


class GmailReportingError(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int = 503, *, consent_revoked: bool = False):
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.consent_revoked = consent_revoked


def gmail_is_configured() -> bool:
    if not settings.GMAIL_REPORTING_ENABLED or not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        return False
    try:
        Fernet(settings.GMAIL_TOKEN_ENCRYPTION_KEY.encode("ascii"))
        return True
    except (ValueError, UnicodeEncodeError):
        return False


def _fernet() -> Fernet:
    if not gmail_is_configured():
        raise GmailReportingError(
            "GMAIL_REPORTING_NOT_CONFIGURED",
            "Gmail reporting is disabled or missing its OAuth/encryption configuration.",
            503,
        )
    return Fernet(settings.GMAIL_TOKEN_ENCRYPTION_KEY.encode("ascii"))


def _encrypt(token: str) -> str:
    return _fernet().encrypt(token.encode("utf-8")).decode("ascii")


def _decrypt(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeEncodeError, ValueError) as exc:
        raise GmailReportingError("GMAIL_TOKEN_DECRYPTION_FAILED", "Stored Gmail authorization could not be opened. Reauthorize email reports.", 503) from exc


def save_gmail_consent(db: Session, *, user_id: str, token_response: dict[str, Any]) -> GmailReportConsent:
    existing = db.get(GmailReportConsent, user_id)
    refresh_token = token_response.get("refresh_token")
    if not refresh_token and existing and existing.enabled:
        refresh_token = _decrypt(existing.refresh_token_encrypted)
    if not refresh_token:
        raise GmailReportingError("GMAIL_OFFLINE_ACCESS_MISSING", "Google did not grant offline access. Enable reports again and approve the requested send permission.", 400)

    expires_in = max(0, min(int(token_response.get("expires_in", 0)), 86400))
    if not existing:
        existing = GmailReportConsent(user_id=user_id, enabled=True, refresh_token_encrypted=_encrypt(refresh_token))
        db.add(existing)
    existing.enabled = True
    existing.refresh_token_encrypted = _encrypt(refresh_token)
    access_token = token_response.get("access_token")
    existing.access_token_encrypted = _encrypt(access_token) if access_token else None
    existing.access_token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in) if access_token else None
    db.commit()
    db.refresh(existing)
    return existing


def has_enabled_consent(db: Session, *, user_id: str) -> bool:
    consent = db.get(GmailReportConsent, user_id)
    return bool(consent and consent.enabled)


def _refresh_access_token(db: Session, consent: GmailReportConsent) -> str:
    now = datetime.now(timezone.utc)
    expiry = consent.access_token_expires_at
    if expiry and expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if consent.access_token_encrypted and expiry and expiry > now + timedelta(seconds=60):
        return _decrypt(consent.access_token_encrypted)

    refresh_token = _decrypt(consent.refresh_token_encrypted)
    try:
        with httpx.Client(timeout=settings.GMAIL_TIMEOUT_SECONDS) as client:
            response = client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
    except httpx.HTTPError as exc:
        raise GmailReportingError("GMAIL_TOKEN_REFRESH_FAILED", "Google could not refresh Gmail permission. Try again later.", 503) from exc

    if response.status_code != 200:
        try:
            code = response.json().get("error")
        except (ValueError, AttributeError):
            code = None
        if code == "invalid_grant":
            db.delete(consent)
            db.commit()
            raise GmailReportingError("GMAIL_CONSENT_REVOKED", "Gmail permission was revoked or expired. Enable email reports again to reconnect.", 401, consent_revoked=True)
        raise GmailReportingError("GMAIL_TOKEN_REFRESH_FAILED", "Google could not refresh Gmail permission. Reauthorize email reports.", 503)

    body = response.json()
    access_token = body.get("access_token")
    if not access_token:
        raise GmailReportingError("GMAIL_TOKEN_REFRESH_FAILED", "Google returned no Gmail access token.", 503)
    expires_in = max(0, min(int(body.get("expires_in", 3600)), 86400))
    consent.access_token_encrypted = _encrypt(access_token)
    consent.access_token_expires_at = now + timedelta(seconds=expires_in)
    db.commit()
    return access_token


def _summary_message(recipient: str, summary: dict[str, Any]) -> str:
    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = "NeuroRecovery Lab activity summary"
    message.set_content(
        "Your requested NeuroRecovery Lab session activity summary:\n\n"
        f"Questions submitted: {summary['questions']}\n"
        f"Research retrievals: {summary['retrievals']}\n"
        f"Completed workflows: {summary['completed']}\n"
        f"Workflow errors: {summary['errors']}\n"
        f"Average answer latency: {summary['average_latency_ms']} ms\n\n"
        "This summary contains aggregate counts only. It omits question text, patient details, and retrieved passages.\n"
    )
    return base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")


def send_activity_summary(
    db: Session,
    *,
    user_id: str,
    recipient: str,
    summary: dict[str, Any],
) -> tuple[int, int]:
    consent = db.get(GmailReportConsent, user_id)
    if not consent or not consent.enabled:
        raise GmailReportingError("GMAIL_CONSENT_REQUIRED", "Email reports are not enabled for this account.", 403)
    access_token = _refresh_access_token(db, consent)
    raw_message = _summary_message(recipient, summary)
    attempts = 2
    for attempt in range(attempts):
        try:
            with httpx.Client(timeout=settings.GMAIL_TIMEOUT_SECONDS) as client:
                response = client.post(
                    GMAIL_SEND_URL,
                    headers={"Authorization": f"Bearer {access_token}"},
                    json={"raw": raw_message},
                )
        except httpx.HTTPError as exc:
            if attempt + 1 < attempts:
                time.sleep(0.25)
                continue
            raise GmailReportingError("GMAIL_DELIVERY_FAILED", "Gmail could not deliver the activity summary.", 503) from exc
        if response.status_code in (408, 429) or response.status_code >= 500:
            if attempt + 1 < attempts:
                time.sleep(0.25)
                continue
        if response.status_code in (401, 403):
            db.delete(consent)
            db.commit()
            raise GmailReportingError("GMAIL_CONSENT_REVOKED", "Gmail permission is no longer valid. Enable reports again to reconnect.", 401, consent_revoked=True)
        if response.status_code >= 400:
            raise GmailReportingError("GMAIL_DELIVERY_FAILED", f"Gmail rejected the activity report (HTTP {response.status_code}).", 429 if response.status_code == 429 else 502)
        return response.status_code, attempt + 1
    raise GmailReportingError("GMAIL_DELIVERY_FAILED", "Gmail could not deliver the activity summary.", 503)


def revoke_gmail_consent(db: Session, *, user_id: str) -> str:
    consent = db.get(GmailReportConsent, user_id)
    if not consent:
        return "already_disabled"
    status = "revoked"
    try:
        refresh_token = _decrypt(consent.refresh_token_encrypted)
        with httpx.Client(timeout=settings.GMAIL_TIMEOUT_SECONDS) as client:
            response = client.post(GOOGLE_REVOKE_URL, data={"token": refresh_token})
        if response.status_code >= 400 and response.status_code != 400:
            status = "remote_revoke_failed"
    except (httpx.HTTPError, GmailReportingError):
        status = "remote_revoke_failed"
    # Consent is withdrawn locally even when Google's revoke endpoint is unreachable.
    db.delete(consent)
    db.commit()
    return status
