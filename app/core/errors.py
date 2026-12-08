"""Standardized Error Responses and Domain Exceptions for Oceania.

Enforces a consistent error response schema across all endpoints,
sanitizing internal details in production and assigning request tracking IDs.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Structured machine-readable error details."""
    code: str = Field(..., description="Standardized error code (e.g. INVALID_QUERY, NOT_FOUND)")
    message: str = Field(..., description="Human-readable error explanation")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Optional parameter validation details")
    request_id: str = Field(default_factory=lambda: f"req_{uuid.uuid4().hex[:10]}")
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ErrorResponse(BaseModel):
    """Top-level unified error response envelope."""
    error: ErrorDetail


class OceaniaException(Exception):
    """Base exception class for Oceania application errors."""
    def __init__(self, message: str, code: str = "OCEANIA_ERROR", status_code: int = 500, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class ScientificQueryError(OceaniaException, ValueError):
    """Raised when query parameters fail scientific constraints."""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        OceaniaException.__init__(self, message, code="INVALID_SCIENTIFIC_QUERY", status_code=400, details=details)


class EntityNotFoundError(OceaniaException):
    """Raised when a dataset, profile, float, or export cannot be found."""
    def __init__(self, entity_type: str, entity_id: str):
        super().__init__(f"{entity_type} '{entity_id}' not found in authentic repository.", code="ENTITY_NOT_FOUND", status_code=404, details={"entity_type": entity_type, "entity_id": entity_id})


class QueryTooLargeError(OceaniaException):
    """Raised when a query exceeds safe synchronous limits."""
    def __init__(self, matching_count: int, max_limit: int):
        super().__init__(
            f"Query matched {matching_count} records, exceeding safe synchronous limit of {max_limit}. Please use pagination or subsetting.",
            code="QUERY_TOO_LARGE",
            status_code=413,
            details={"matching_count": matching_count, "max_limit": max_limit},
        )


class ProviderUnavailableError(OceaniaException):
    """Raised when an external data provider (Copernicus/ARGO) is offline."""
    def __init__(self, provider_name: str, reason: str = ""):
        super().__init__(
            f"Provider '{provider_name}' is currently unavailable. {reason}".strip(),
            code="PROVIDER_UNAVAILABLE",
            status_code=503,
            details={"provider": provider_name},
        )


class SecurityViolationError(OceaniaException, ValueError):
    """Raised on path traversal or unauthorized command attempts."""
    def __init__(self, message: str = "Security policy violation detected."):
        OceaniaException.__init__(self, message, code="SECURITY_VIOLATION", status_code=403)
