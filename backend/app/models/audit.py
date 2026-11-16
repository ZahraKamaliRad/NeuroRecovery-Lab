"""Persistent audit events and encrypted, opt-in Gmail reporting consent."""

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB

from backend.app.database import Base

JSON_DOCUMENT = JSON().with_variant(JSONB(), "postgresql")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    event_id = Column(String(36), primary_key=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    session_id = Column(
        String(36), ForeignKey("consultation_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    correlation_id = Column(String(64), nullable=True, index=True)
    event_type = Column(String(80), nullable=False, index=True)
    event_metadata = Column("metadata", JSON_DOCUMENT, nullable=False, default=dict)

    __table_args__ = (
        Index("ix_audit_events_session_time", "session_id", "timestamp"),
        Index("ix_audit_events_user_time", "user_id", "timestamp"),
        Index("ix_audit_events_correlation", "correlation_id", "timestamp"),
    )


class GmailReportConsent(Base):
    __tablename__ = "gmail_report_consents"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    enabled = Column(Boolean, nullable=False, default=True)
    refresh_token_encrypted = Column(Text, nullable=False)
    access_token_encrypted = Column(Text, nullable=True)
    access_token_expires_at = Column(DateTime(timezone=True), nullable=True)
    granted_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
