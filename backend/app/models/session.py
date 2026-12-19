"""
NeuroRecovery Lab - Session & Message Models (Batch 03)
Development-only access policy:
Until Google OAuth authentication is introduced in Batch 04, all sessions
use a default development user identity ('dev-student-user').
"""

import uuid
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, func
from sqlalchemy.orm import relationship
from backend.app.database import Base


class ConsultationSession(Base):
    __tablename__ = "consultation_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(String(10), nullable=True)
    title = Column(String(200), nullable=False)
    mode = Column(String(30), nullable=False, default="rag")
    # Development-only access policy marker
    owner_user_id = Column(String(100), nullable=False, default="dev-student-user")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    messages = relationship(
        "SessionMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="SessionMessage.created_at"
    )


class SessionMessage(Base):
    __tablename__ = "session_messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(
        String(36),
        ForeignKey("consultation_sessions.id", ondelete="CASCADE"),
        nullable=False
    )
    role = Column(String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    mode = Column(String(30), nullable=False, default="rag")
    citation_ids = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("ConsultationSession", back_populates="messages")
