"""
NeuroRecovery Lab - Backend Configuration (Batch 03)
Loads configuration strictly from environment variables.
"""

import os
from typing import List
from urllib.parse import quote_plus
from pydantic import Field
try:
    from pydantic_settings import BaseSettings
except ImportError:
    class BaseSettings:
        pass

# Load .env file
def _load_env():
    candidates = [
        os.path.join(os.path.dirname(__file__), "..", ".env"),
        os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
        ".env",
    ]
    for path in candidates:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip("'\"")
                    if k not in os.environ:
                        os.environ[k] = v
            break

_load_env()


class Settings:
    PROJECT_NAME: str = "NeuroRecovery Lab API"
    VERSION: str = "0.4.0"
    API_PREFIX: str = "/api"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # PostgreSQL configuration
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT: str = os.getenv("POSTGRES_PORT", "5432")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "neurorecovery_lab")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "")
    ALLOW_SQLITE_FALLBACK: bool = os.getenv("ALLOW_SQLITE_FALLBACK", "true").strip().lower() in ("1", "true", "yes", "on")

    # Primary Database URL
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"postgresql+psycopg://{quote_plus(os.getenv('POSTGRES_USER', 'postgres'))}:{quote_plus(os.getenv('POSTGRES_PASSWORD', ''))}@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('POSTGRES_PORT', '5432')}/{os.getenv('POSTGRES_DB', 'neurorecovery_lab')}"
    )

    # SQLite fallback database URL for testing or offline dev environments
    SQLITE_FALLBACK_URL: str = os.getenv(
        "SQLITE_FALLBACK_URL",
        f"sqlite:///{os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'dev_offline.db'))}"
    )

    # Google OAuth 2.0 & Session Configuration (Batch 04)
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI: str = os.getenv(
        "GOOGLE_REDIRECT_URI", "http://127.0.0.1:8000/api/auth/callback"
    )
    SESSION_SECRET_KEY: str = os.getenv(
        "SESSION_SECRET_KEY", "neurorecovery-insecure-dev-session-key-change-in-prod-32bytes!"
    )
    SESSION_COOKIE_NAME: str = os.getenv("SESSION_COOKIE_NAME", "neurorecovery_session")
    SESSION_COOKIE_AGE_SECS: int = int(os.getenv("SESSION_COOKIE_AGE_SECS", str(7 * 24 * 3600)))
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://127.0.0.1:3000")

    # Semantic retrieval. The schema is intentionally fixed at 384 dimensions;
    # changing model name/revision requires a deliberate corpus rebuild.
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", "sentence-transformers")
    EMBEDDING_MODEL_NAME: str = os.getenv(
        "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
    )
    EMBEDDING_MODEL_REVISION: str = os.getenv("EMBEDDING_MODEL_REVISION", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41")
    EMBEDDING_DIMENSION: int = int(os.getenv("EMBEDDING_DIMENSION", "384"))
    EMBEDDING_DEVICE: str = os.getenv("EMBEDDING_DEVICE", "cpu")
    EMBEDDING_BATCH_SIZE: int = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
    EMBEDDING_MAX_RETRIES: int = min(max(int(os.getenv("EMBEDDING_MAX_RETRIES", "3")), 0), 5)
    EMBEDDING_RETRY_DELAY_SECONDS: float = float(
        os.getenv("EMBEDDING_RETRY_DELAY_SECONDS", "1.0")
    )
    RETRIEVAL_DEFAULT_TOP_K: int = int(os.getenv("RETRIEVAL_DEFAULT_TOP_K", "6"))
    RETRIEVAL_MAX_TOP_K: int = min(max(int(os.getenv("RETRIEVAL_MAX_TOP_K", "25")), 1), 100)
    WORKFLOW_MIN_RELEVANCE: float = float(os.getenv("WORKFLOW_MIN_RELEVANCE", "0.35"))
    # PostgreSQL statement timeout used by orchestration database nodes.
    WORKFLOW_DB_STATEMENT_TIMEOUT_MS: int = min(
        max(int(os.getenv("WORKFLOW_DB_STATEMENT_TIMEOUT_MS", "15000")), 1000), 120000
    )

    # Provider-neutral settings for OpenAI-compatible endpoints.
    # Legacy environment names remain supported for existing installations.
    _llm_selected: bool = bool(os.getenv("LLM_API_KEY") or os.getenv("LLM_BASE_URL") or os.getenv("LLM_MODEL"))
    _gapgpt_selected: bool = bool(os.getenv("GAPGPT_API_KEY") or os.getenv("GAPGPT_ENDPOINT"))
    _provider_prefix: str = "LLM" if _llm_selected else ("GAPGPT" if _gapgpt_selected else "DEEPSEEK")
    DEEPSEEK_API_STYLE: str = (
        os.getenv(f"{_provider_prefix}_API_STYLE")
        or ("responses" if _provider_prefix == "GAPGPT" else "chat_completions")
    ).strip().lower()
    DEEPSEEK_REASONING_EFFORT: str = (os.getenv(f"{_provider_prefix}_REASONING_EFFORT") or ("" if _llm_selected else "none")).strip().lower()
    if _llm_selected:
        DEEPSEEK_API_KEY: str = os.getenv("LLM_API_KEY", "")
        DEEPSEEK_ENDPOINT: str = os.getenv("LLM_BASE_URL", "")
        DEEPSEEK_MODEL: str = os.getenv("LLM_MODEL", "")
    elif _gapgpt_selected:
        DEEPSEEK_API_KEY: str = os.getenv("GAPGPT_API_KEY", "")
        DEEPSEEK_ENDPOINT: str = os.getenv("GAPGPT_ENDPOINT") or "https://api.gapgpt.ir/v1"
        DEEPSEEK_MODEL: str = os.getenv("MODEL_NAME") or "gapgpt/deepseek-v4.1-flash"
    elif DEEPSEEK_API_STYLE == "responses":
        DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
        DEEPSEEK_ENDPOINT = os.getenv("DEEPSEEK_ENDPOINT") or "https://api.gapgpt.ir/v1"
        DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL") or "gapgpt/deepseek-v4.1-flash"
    else:
        DEEPSEEK_API_KEY = os.getenv("AVALAI_API_KEY") or os.getenv("DEEPSEEK_API_KEY", "")
        DEEPSEEK_ENDPOINT = os.getenv("AVALAI_ENDPOINT") or os.getenv("DEEPSEEK_ENDPOINT") or "https://api.avalai.ir/v1"
        DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL") or "deepseek-v4.1-flash"
    DEEPSEEK_TIMEOUT_SECONDS: float = min(max(float(os.getenv(f"{_provider_prefix}_TIMEOUT_SECONDS") or ("90" if _provider_prefix != "DEEPSEEK" else "45")), 1.0), 120.0)
    DEEPSEEK_MAX_RETRIES: int = min(max(int(os.getenv(f"{_provider_prefix}_MAX_RETRIES") or ("3" if _provider_prefix != "DEEPSEEK" else "2")), 0), 5)
    DEEPSEEK_RETRY_BACKOFF_SECONDS: float = min(
        max(float(os.getenv(f"{_provider_prefix}_RETRY_BACKOFF_SECONDS") or ("5.0" if _provider_prefix != "DEEPSEEK" else "1.0")), 0.0), 10.0
    )
    DEEPSEEK_MAX_TOKENS: int = int(os.getenv(f"{_provider_prefix}_MAX_TOKENS") or "4096")

    OAUTH_STATE_COOKIE_NAME: str = "neurorecovery_oauth_state"
    GMAIL_REPORTING_ENABLED: bool = os.getenv("GMAIL_REPORTING_ENABLED", "false").strip().lower() in ("1", "true", "yes", "on")
    GMAIL_REDIRECT_URI: str = os.getenv("GMAIL_REDIRECT_URI", "http://127.0.0.1:8000/api/audit/email/callback")
    GMAIL_TOKEN_ENCRYPTION_KEY: str = os.getenv("GMAIL_TOKEN_ENCRYPTION_KEY", "")
    GMAIL_TIMEOUT_SECONDS: float = min(max(float(os.getenv("GMAIL_TIMEOUT_SECONDS", "10")), 1.0), 30.0)
    GMAIL_MAX_REPORTS_PER_HOUR: int = min(max(int(os.getenv("GMAIL_MAX_REPORTS_PER_HOUR", "5")), 1), 20)
    GMAIL_OAUTH_STATE_COOKIE_NAME: str = "neurorecovery_gmail_oauth_state"
    OAUTH_SCOPES: str = "openid email profile"

    # Narrow development CORS origins for the frontend
    CORS_ORIGINS: List[str] = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ]


settings = Settings()
