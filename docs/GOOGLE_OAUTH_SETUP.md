# NeuroRecovery Lab — Google OAuth 2.0 / OpenID Connect Setup Guide (Batch 04)

This guide provides complete instructions for configuring **Google Cloud Console**, setting up OAuth 2.0 credentials for local development, managing secure session cookies, and understanding production deployment requirements.

---

## 1. Architectural Overview & Security Model

NeuroRecovery Lab uses **Google OAuth 2.0 / OpenID Connect (Authorization Code Flow)** as its sole identity provider:

1. **Backend-Managed Session:**
   - The browser never handles or stores Google client secrets or long-lived refresh tokens.
   - Upon successful ID Token verification, the backend issues an **HttpOnly, SameSite=Lax** session cookie (`neurorecovery_session`).
   - JavaScript code in the browser cannot read or access this cookie (`document.cookie`), preventing XSS token exfiltration.
2. **Stable Subject Identifier (`sub`):**
   - User identity in PostgreSQL (`users` table) is uniquely keyed to Google's immutable **`sub`** claim (e.g. `118239401928374619283`), **not** email alone.
   - If a student changes their Google primary email address, their research sessions and notes remain securely mapped to their stable `sub`.
3. **CSRF & State Protection:**
   - The `/api/auth/login` endpoint generates an HMAC-SHA256 signed, timestamped state token stored in a short-lived (15-min) HttpOnly cookie (`neurorecovery_oauth_state`).
   - The `/api/auth/callback` verifies that the state matches the signed cookie before exchanging tokens.
4. **Scope Minimization:**
   - Strictly requests `openid`, `email`, and `profile`.
   - Normal sign-in requests no Gmail or Drive access. Optional Gmail activity reporting uses a separate consent flow described below.

---

## 2. Google Cloud Console Configuration (Step-by-Step)

### Step 1: Create or Select a GCP Project
1. Navigate to the [Google Cloud Console](https://console.cloud.google.com/).
2. Click the project dropdown at the top and select **New Project**.
3. Name your project (e.g. `NeuroRecovery-Lab-Auth`) and click **Create**.

### Step 2: Configure OAuth Consent Screen
1. In the left navigation menu, go to **APIs & Services** > **OAuth consent screen**.
2. Select User Type:
   - **Internal:** If restricted to your university/organization Google Workspace domain.
   - **External:** If allowing any student with a personal or institutional Google account. Click **Create**.
3. Fill in the App Information:
   - **App name:** `NeuroRecovery Lab`
   - **User support email:** Your email address.
   - **Developer contact information:** Your email address.
4. Click **Save and Continue**.
5. Scopes Step:
   - Click **Add or Remove Scopes**.
   - Select the 3 standard non-sensitive OpenID Connect scopes:
     - `.../auth/userinfo.email`
     - `.../auth/userinfo.profile`
     - `openid`
   - Click **Update** and then **Save and Continue**.
6. (If External & In Testing): Add Test Users:
   - Add your own Google email address and any student test emails to the list of authorized test users.
   - Click **Save and Continue**.

### Step 3: Create OAuth 2.0 Credentials (Client ID)
1. Go to **APIs & Services** > **Credentials**.
2. Click **Create Credentials** > **OAuth client ID**.
3. Application Type: Select **Web application**.
4. Name: `NeuroRecovery Lab Local Web Client`.
5. **Authorized JavaScript origins:**
   - `http://localhost:3000`
   - `http://127.0.0.1:3000`
   - `http://localhost:8000`
   - `http://127.0.0.1:8000`
6. **Authorized redirect URIs:**
   - `http://127.0.0.1:8000/api/auth/callback`
   - `http://localhost:8000/api/auth/callback`
7. Click **Create**.
8. Copy the generated **Client ID** and **Client Secret**.

---

## 3. Environment Variable Configuration

Create or update your `.env` file in the project root or `backend/.env`:

```ini
# Application Mode
APP_ENV=development
LOG_LEVEL=INFO

# PostgreSQL Connection
POSTGRES_HOST=localhost
POSTGRES_PORT=5433
POSTGRES_DB=neurorecovery_lab
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_postgres_password

# ==============================================================================
# Google OAuth 2.0 / OpenID Connect (Batch 04)
# ==============================================================================
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/api/auth/callback

# Backend Session & CSRF Signing Key (generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"`)
SESSION_SECRET_KEY=replace_with_your_own_random_session_secret

# Session Cookie Configuration
SESSION_COOKIE_NAME=neurorecovery_session
SESSION_COOKIE_AGE_SECS=604800

# Frontend URL (for post-login redirection)
FRONTEND_URL=http://127.0.0.1:3000
```

> [!CAUTION]
> **Security Notice:** Never commit `.env` or your real `GOOGLE_CLIENT_SECRET` into version control. Ensure `.env` is listed in `.gitignore`.

---

## 4. Localhost vs Production HTTPS Requirements

| Requirement | Local Development (`APP_ENV=development`) | Production Deployment (`APP_ENV=production`) |
|---|---|---|
| **Protocol** | HTTP permitted on `localhost` or `127.0.0.1`. | Strict **HTTPS / TLS 1.3** required everywhere. |
| **Redirect URI** | `http://127.0.0.1:8000/api/auth/callback` | `https://api.example.com/api/auth/callback` (must use HTTPS). |
| **Session Cookie `Secure` Flag** | `Secure=False` (allows transmission over local HTTP). | `Secure=True` (browser rejects cookie if transmitted over unencrypted HTTP). |
| **Session Cookie `SameSite`** | `SameSite=Lax` | `SameSite=Lax` or `SameSite=Strict`. |
| **Session Cookie `HttpOnly`** | `HttpOnly=True` (always enabled). | `HttpOnly=True` (always enabled). |
| **Local Dev Mock Login** | Available at `POST /api/auth/dev-login` for offline testing. | Strictly disabled (returns 403 Forbidden). |

---

## 5. Development Offline Mock Login

When working offline or before Google Cloud credentials are provisioned, you can authenticate using the development login endpoint:

```bash
curl -X POST "http://127.0.0.1:8000/api/auth/dev-login" \
     -H "Content-Type: application/json" \
     -d '{
       "email": "student@university.edu",
       "name": "Sarah Student",
       "role": "student"
     }' \
     -c cookies.txt
```

This issues an identical session cookie and registers a synthetic user with a deterministic Google `sub` (`google-dev-sub-student@university.edu`).

## Optional Gmail activity reporting

The local API includes an opt-in email activity summary feature. Normal sign-in does not require this setup. To enable it, first configure Google sign-in as above.

1. Enable the Gmail API in your Google Cloud project and register `http://127.0.0.1:8000/api/audit/email/callback` as an additional authorized redirect URI.
2. Add the Gmail send scope `https://www.googleapis.com/auth/gmail.send` to the consent configuration. Test users must authorize this separate scope.
3. Generate an encryption key locally with `docker compose exec api python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` or the same Python command in an installed virtual environment. Store it privately in `.env`.
4. Configure `GMAIL_REPORTING_ENABLED=true`, `GMAIL_REDIRECT_URI=http://127.0.0.1:8000/api/audit/email/callback`, and `GMAIL_TOKEN_ENCRYPTION_KEY` with that generated key. Restart the API with `docker compose up -d api`.
5. After signing in, use the Gmail status and report endpoints under **Audit and Activity** in [the API docs](http://127.0.0.1:8000/docs). Open [the local Gmail authorization endpoint](http://127.0.0.1:8000/api/audit/email/authorize) in the signed-in browser for separate consent. Sending a report requires an explicit request for an owned session. The feature requests send access only.

Keep the encryption key stable for the local data volume. If it is lost or replaced, previously encrypted Gmail authorization must be renewed.

---

## 6. Verification and Automated Testing

Run the full authentication test suite:
```bash
python -m unittest backend/tests/test_auth.py
```

This verifies:
1. Cryptographic HMAC state generation and CSRF verification.
2. Login endpoint 307 redirection to Google OpenID Connect consent screen.
3. User upserting anchored to Google's stable `sub` (resilient to email changes).
4. Session issuance with 7-day expiration.
5. Multi-tenant session ownership isolation (User B receives 403 Forbidden when trying to read or append to User A's session).
6. Sign-out revocation and cookie clearing.
