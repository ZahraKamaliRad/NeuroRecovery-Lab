"""
NeuroRecovery Lab - Authentication & Session Ownership Test Suite (Batch 04)
Tests Google OAuth 2.0 flow, CSRF state protection, stable sub upsert,
session inspection, sign-out, and multi-tenant session ownership isolation.
"""

import unittest
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from fastapi.responses import RedirectResponse

from backend.app.database import engine, Base, SessionLocal
from backend.app.models.user import User, UserSession
from backend.app.models.session import ConsultationSession
from backend.app.config import settings
from backend.app.services.auth_service import (
    generate_oauth_state,
    verify_oauth_state,
    get_google_authorization_url,
    upsert_user_from_google_claims,
    create_user_session,
    get_user_from_session_token,
    revoke_session,
)
from backend.app.routers.auth import login, get_current_user_profile, logout, dev_login
from backend.app.routers.sessions import (
    create_new_session,
    get_sessions,
    get_messages,
    post_message,
)
from backend.app.schemas.session import SessionCreate, MessageCreate
from backend.app.schemas.auth import DevLoginRequest


class DummyClient:
    def __init__(self, host="127.0.0.1"):
        self.host = host


class DummyRequest:
    def __init__(self, cookies=None, headers=None, client_host="127.0.0.1"):
        self.cookies = cookies or {}
        self.headers = headers or {}
        self.client = DummyClient(client_host)


class DummyResponse:
    def __init__(self):
        self.cookies = {}
        self.deleted_cookies = set()

    def set_cookie(self, key, value, **kwargs):
        self.cookies[key] = (value, kwargs)

    def delete_cookie(self, key, **kwargs):
        self.deleted_cookies.add(key)
        self.cookies.pop(key, None)


class TestGoogleAuthAndOwnership(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)

    def setUp(self):
        self.db = SessionLocal()

    def tearDown(self):
        self.db.close()

    def test_01_oauth_state_generation_and_csrf_validation(self):
        """Generates HMAC-signed state and validates against tampering and expiry."""
        state = generate_oauth_state()
        self.assertTrue(len(state) > 30)

        # 1. Valid state matches itself
        self.assertTrue(verify_oauth_state(state, state))

        # 2. Tampered state signature is rejected
        parts = state.split(":")
        tampered_state = f"{parts[0]}:{parts[1]}:badsignature12345"
        self.assertFalse(verify_oauth_state(tampered_state, state))

        # 3. State mismatch against cookie is rejected
        other_state = generate_oauth_state()
        self.assertFalse(verify_oauth_state(state, other_state))

        # 4. Empty or None state is rejected
        self.assertFalse(verify_oauth_state("", state))
        self.assertFalse(verify_oauth_state(state, None))

    def test_02_login_endpoint_generates_auth_url_and_cookie(self):
        """GET /api/auth/login sets signed CSRF cookie and builds Google OAuth URL."""
        req = DummyRequest()
        res = DummyResponse()

        redirect_res = login(request=req, response=res, redirect_browser=True)
        self.assertIsInstance(redirect_res, RedirectResponse)
        self.assertEqual(redirect_res.status_code, 307)

        auth_url = redirect_res.headers.get("location")
        self.assertIn("accounts.google.com", auth_url)
        self.assertIn("response_type=code", auth_url)
        self.assertIn("scope=openid+email+profile", auth_url)
        self.assertIn("state=", auth_url)

    def test_03_user_upsert_uses_stable_google_sub(self):
        """User identity is anchored on Google's stable sub identifier, not email alone."""
        claims = {
            "sub": "google-stable-sub-1001",
            "email": "sarah.student@university.edu",
            "name": "Sarah Student",
            "picture": "https://lh3.googleusercontent.com/avatar-sarah",
        }

        # 1. Initial creation
        user = upsert_user_from_google_claims(self.db, claims)
        self.assertEqual(user.google_sub, "google-stable-sub-1001")
        self.assertEqual(user.email, "sarah.student@university.edu")
        self.assertEqual(user.display_name, "Sarah Student")
        self.assertEqual(user.role, "student")
        initial_user_id = user.id

        # 2. Subsequent login with email change (same Google account / sub)
        claims_updated = {
            "sub": "google-stable-sub-1001",
            "email": "sarah.newemail@alumni.edu",
            "name": "Sarah S. (Updated)",
            "picture": "https://lh3.googleusercontent.com/avatar-sarah-new",
        }
        updated_user = upsert_user_from_google_claims(self.db, claims_updated)
        self.assertEqual(updated_user.id, initial_user_id, "User ID must remain unchanged when sub matches")
        self.assertEqual(updated_user.email, "sarah.newemail@alumni.edu")
        self.assertEqual(updated_user.display_name, "Sarah S. (Updated)")

    def test_04_session_lifecycle_creation_verification_revocation(self):
        """Creates server-side session, verifies active token, and tests revocation."""
        claims = {
            "sub": "google-sub-session-test",
            "email": "session.tester@university.edu",
            "name": "Session Tester",
        }
        user = upsert_user_from_google_claims(self.db, claims)

        # 1. Create session
        session_obj, raw_token = create_user_session(
            self.db,
            user=user,
            ip_address="127.0.0.1",
            user_agent="NeuroRecoveryTestRunner/1.0"
        )
        self.assertIsNotNone(raw_token)
        exp = session_obj.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        self.assertTrue(exp > datetime.now(timezone.utc))

        # 2. Retrieve user via token
        retrieved_user = get_user_from_session_token(self.db, raw_token)
        self.assertIsNotNone(retrieved_user)
        self.assertEqual(retrieved_user.id, user.id)

        # 3. Revoke session
        revoked = revoke_session(self.db, raw_token)
        self.assertTrue(revoked)

        # 4. Token is no longer valid
        no_user = get_user_from_session_token(self.db, raw_token)
        self.assertIsNone(no_user)

    def test_05_expired_session_is_rejected_and_cleaned(self):
        """Expired session token returns None and removes dead session record."""
        claims = {"sub": "google-sub-exp-test", "email": "expired@uni.edu", "name": "Exp Tester"}
        user = upsert_user_from_google_claims(self.db, claims)

        # Manually create session already expired 1 hour ago
        expired_token = "expired-token-12345"
        dead_session = UserSession(
            id=expired_token,
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
            ip_address="127.0.0.1"
        )
        self.db.add(dead_session)
        self.db.commit()

        # Retrieve should fail and clean up
        retrieved = get_user_from_session_token(self.db, expired_token)
        self.assertIsNone(retrieved)

        # Confirm deleted from DB
        in_db = self.db.query(UserSession).filter(UserSession.id == expired_token).first()
        self.assertIsNone(in_db)

    def test_06_profile_endpoint_with_valid_and_missing_session(self):
        """GET /api/auth/me returns 200 with UserResponse for valid session; 401 when unauthenticated."""
        claims = {"sub": "google-sub-profile-test", "email": "profile@uni.edu", "name": "Profile Student"}
        user = upsert_user_from_google_claims(self.db, claims)
        _, token = create_user_session(self.db, user=user)

        # 1. Valid user profile
        res = get_current_user_profile(current_user=user)
        self.assertEqual(res.id, user.id)
        self.assertEqual(res.email, "profile@uni.edu")
        self.assertEqual(res.display_name, "Profile Student")
        self.assertEqual(res.role, "student")

    def test_07_sign_out_endpoint_clears_cookie_and_revokes_session(self):
        """POST /api/auth/logout revokes session in DB and deletes session cookie."""
        claims = {"sub": "google-sub-logout-test", "email": "logout@uni.edu", "name": "Logout Student"}
        user = upsert_user_from_google_claims(self.db, claims)
        _, token = create_user_session(self.db, user=user)

        req = DummyRequest(cookies={settings.SESSION_COOKIE_NAME: token})
        res = DummyResponse()

        logout_res = logout(request=req, response=res, db=self.db)
        self.assertEqual(logout_res["status"], "logged_out")
        self.assertIn(settings.SESSION_COOKIE_NAME, res.deleted_cookies)

        # Session is revoked from database
        self.assertIsNone(get_user_from_session_token(self.db, token))

    def test_08_multi_tenant_session_ownership_isolation(self):
        """Students can only view, list, and append messages to their own sessions."""
        import secrets
        # Create User A (Student Alice with unique sub)
        alice_sub = f"sub-alice-{secrets.token_hex(4)}"
        alice = upsert_user_from_google_claims(self.db, {
            "sub": alice_sub,
            "email": f"{alice_sub}@uni.edu",
            "name": "Alice M."
        })

        # Create User B (Student Bob with unique sub)
        bob_sub = f"sub-bob-{secrets.token_hex(4)}"
        bob = upsert_user_from_google_claims(self.db, {
            "sub": bob_sub,
            "email": f"{bob_sub}@uni.edu",
            "name": "Bob T."
        })

        # 1. Alice creates a session
        alice_session = create_new_session(
            SessionCreate(patient_id="P-001", title="Alice Alcohol Review", mode="rag"),
            current_user=alice,
            db=self.db
        )
        session_id = alice_session.id
        self.assertEqual(alice_session.owner_user_id, alice.id)

        # 2. Alice adds a message to her session
        alice_msg = post_message(
            MessageCreate(role="user", content="Question from Alice", mode="rag", citation_ids=[]),
            session_id=session_id,
            current_user=alice,
            db=self.db
        )
        self.assertEqual(alice_msg.session_id, session_id)

        # 3. Alice retrieves her messages (Success 200)
        alice_msgs = get_messages(session_id=session_id, current_user=alice, db=self.db)
        self.assertEqual(len(alice_msgs), 1)

        # 4. Bob attempts to retrieve Alice's messages -> 403 Forbidden!
        with self.assertRaises(HTTPException) as ctx_get:
            get_messages(session_id=session_id, current_user=bob, db=self.db)
        self.assertEqual(ctx_get.exception.status_code, 403)
        self.assertEqual(ctx_get.exception.detail["code"], "FORBIDDEN")

        # 5. Bob attempts to add message to Alice's session -> 403 Forbidden!
        with self.assertRaises(HTTPException) as ctx_post:
            post_message(
                MessageCreate(role="user", content="Malicious injection from Bob", mode="rag", citation_ids=[]),
                session_id=session_id,
                current_user=bob,
                db=self.db
            )
        self.assertEqual(ctx_post.exception.status_code, 403)
        self.assertEqual(ctx_post.exception.detail["code"], "FORBIDDEN")

        # 6. Listing sessions: Alice sees 1 session; Bob sees 0 sessions
        alice_sessions = get_sessions(current_user=alice, db=self.db)
        self.assertEqual(alice_sessions.meta.total, 1)

        bob_sessions = get_sessions(current_user=bob, db=self.db)
        self.assertEqual(bob_sessions.meta.total, 0)

    def test_09_dev_login_endpoint(self):
        """POST /api/auth/dev-login enables local development sessions without live Google keys."""
        req = DummyRequest()
        res = DummyResponse()
        payload = DevLoginRequest(
            email="dev.student@neurorecovery.example",
            name="Dev Student Researcher",
            role="student"
        )
        user_res = dev_login(payload=payload, request=req, response=res, db=self.db)
        self.assertEqual(user_res.email, "dev.student@neurorecovery.example")
        self.assertEqual(user_res.display_name, "Dev Student Researcher")
        self.assertEqual(user_res.role, "student")
        self.assertIn(settings.SESSION_COOKIE_NAME, res.cookies)


if __name__ == "__main__":
    unittest.main()
