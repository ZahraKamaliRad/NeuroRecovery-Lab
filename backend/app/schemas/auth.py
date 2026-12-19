"""
NeuroRecovery Lab - Authentication Pydantic Schemas (Batch 04)
Request and response models for Google OAuth 2.0 user sessions.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(description="Unique system user UUID")
    email: str = Field(description="User primary email verified by Google")
    display_name: str = Field(description="User full display name")
    avatar_url: Optional[str] = Field(default=None, description="Google profile picture URL")
    role: str = Field(default="student", description="System role: student, researcher, admin")
    is_active: bool = Field(default=True, description="Account active status")
    created_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None


class AuthSessionInfo(BaseModel):
    authenticated: bool
    user: Optional[UserResponse] = None


class LoginUrlResponse(BaseModel):
    authorization_url: str
    scopes: str
    state: str


class DevLoginRequest(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", description="Valid user email address")
    name: str = Field(min_length=2, max_length=100)
    role: str = Field(default="student", pattern=r"^(student|researcher|admin)$")
    avatar_url: Optional[str] = None
