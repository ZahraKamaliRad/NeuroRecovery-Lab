"""
NeuroRecovery Lab - Database Connection Configuration (Batch 02)
Reads credentials strictly from environment variables.
"""

import os
from typing import Dict, Optional
from urllib.parse import urlparse

# Load environment variables if .env file exists
def load_env_file(filepath: Optional[str] = None) -> None:
    """Lightweight .env file loader avoiding external dependency if dotenv is not installed."""
    if not filepath:
        candidate_paths = [
            os.path.join(os.path.dirname(__file__), "..", ".env"),
            os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
            ".env",
        ]
        for path in candidate_paths:
            if os.path.exists(path):
                filepath = path
                break

    if filepath and os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k not in os.environ:
                    os.environ[k] = v

load_env_file()


def get_db_config() -> Dict[str, str]:
    """
    Returns database connection configuration parsed from environment variables.
    Never hardcodes default production passwords.
    """
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        parsed = urlparse(database_url)
        return {
            "host": parsed.hostname or "localhost",
            "port": str(parsed.port or 5432),
            "database": parsed.path.lstrip("/") if parsed.path else "neurorecovery_lab",
            "user": parsed.username or "postgres",
            "password": parsed.password or "",
            "url": database_url,
        }

    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "neurorecovery_lab")
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "")

    url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    return {
        "host": host,
        "port": port,
        "database": db,
        "user": user,
        "password": password,
        "url": url,
    }
