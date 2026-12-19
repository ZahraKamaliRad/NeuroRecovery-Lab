"""
NeuroRecovery Lab - Common Pydantic v2 Schemas (Batch 03)
Standard healthcheck, error, and pagination models.
"""

from typing import Generic, TypeVar, List, Optional, Any
from pydantic import BaseModel, Field

T = TypeVar("T")


class HealthResponse(BaseModel):
    status: str = Field(default="ok", description="Overall service status")
    database_connected: bool = Field(description="Database connectivity status")
    version: str = Field(description="API service version")
    app_env: str = Field(description="Current application environment")
    database_backend: str = Field(default="unknown", description="Active SQL database backend")
    retrieval_corpus_ready: bool = Field(default=False, description="At least one embedded research passage is available")
    deepseek_configured: bool = Field(default=False, description="A server-side model key is configured")
    google_oauth_configured: bool = Field(default=False, description="Google OAuth client credentials are configured")
    gmail_reporting_configured: bool = Field(default=False, description="Optional Gmail reporting is enabled and encrypted-token storage is configured")


class ErrorDetail(BaseModel):
    code: str = Field(description="Machine-readable error code")
    message: str = Field(description="Human-readable error explanation")
    details: Optional[Any] = Field(default=None, description="Optional diagnostic details or validation errors")


class ErrorResponse(BaseModel):
    error: ErrorDetail


class PaginationMeta(BaseModel):
    total: int = Field(ge=0, description="Total count of available items")
    limit: int = Field(ge=1, description="Requested maximum items per page")
    offset: int = Field(ge=0, description="Number of items skipped")
    has_more: bool = Field(description="Whether more items exist beyond the current page")


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T] = Field(description="List of items for current page")
    meta: PaginationMeta
