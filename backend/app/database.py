"""
NeuroRecovery Lab - Database Setup (SQLAlchemy 2.x)
Provides database engine, SessionLocal, Base, and get_db dependency.
"""

import logging
import socket
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from backend.app.config import settings

logger = logging.getLogger("neurorecovery.database")

Base = declarative_base()


def is_port_open(host: str, port: int, timeout: float = 0.2) -> bool:
    """Fast non-blocking check to see if database port is listening."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def create_configured_engine():
    """
    Creates an engine using DATABASE_URL (PostgreSQL) if reachable.
    If PostgreSQL is unreachable, immediately falls back to local SQLite for instant dev/test.
    """
    db_url = settings.DATABASE_URL
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)

    port = int(settings.POSTGRES_PORT) if settings.POSTGRES_PORT.isdigit() else 5432
    if is_port_open(settings.POSTGRES_HOST, port):
        try:
            engine = create_engine(
                db_url,
                pool_pre_ping=True,
                connect_args={"connect_timeout": 2} if "psycopg" in db_url else {}
            )
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info(f"Connected to primary PostgreSQL database at {settings.POSTGRES_HOST}:{port}")
            return engine, True
        except Exception as e:
            if not settings.ALLOW_SQLITE_FALLBACK:
                raise RuntimeError("PostgreSQL is reachable but the configured database connection failed; SQLite fallback is disabled.") from e
            logger.exception("PostgreSQL port responded but the database connection failed; using SQLite fallback.")

    if not settings.ALLOW_SQLITE_FALLBACK:
        raise RuntimeError(f"PostgreSQL is not reachable at {settings.POSTGRES_HOST}:{port}; SQLite fallback is disabled.")
    logger.info("PostgreSQL is not reachable. Using local SQLite development database.")
    sqlite_engine = create_engine(
        settings.SQLITE_FALLBACK_URL,
        connect_args={"check_same_thread": False}
    )
    return sqlite_engine, False


engine, is_postgres_connected = create_configured_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency to yield a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    """Checks whether the database connection is currently healthy."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
