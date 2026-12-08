"""Production-Hardened Middleware and Global Exception Handlers.

Provides Request ID tracking, latency logging, and uniform JSON error envelopes
sanitizing stack traces and internal details in production mode while preserving
backward compatibility.
"""

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Callable

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.errors import ErrorDetail, ErrorResponse, OceaniaException

logger = logging.getLogger("oceania.access")


async def request_tracking_middleware(request: Request, call_next: Callable) -> Response:
    """Assign X-Request-ID header and log structured latency metrics."""
    req_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex[:10]}"
    request.state.request_id = req_id

    start_time = time.time()
    response = await call_next(request)
    duration_ms = round((time.time() - start_time) * 1000.0, 2)

    response.headers["X-Request-ID"] = req_id
    response.headers["X-Response-Time-Ms"] = str(duration_ms)

    # Structured access log
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f"[{req_id}] {request.method} {request.url.path} -> {response.status_code} ({duration_ms}ms) [{client_ip}]")

    return response


def register_exception_handlers(app: FastAPI) -> None:
    """Register uniform JSON error envelope handlers on FastAPI application."""

    @app.exception_handler(OceaniaException)
    async def oceania_exception_handler(request: Request, exc: OceaniaException):
        req_id = getattr(request.state, "request_id", f"req_{uuid.uuid4().hex[:10]}")
        error_detail = ErrorDetail(
            code=exc.code,
            message=exc.message,
            details=exc.details,
            request_id=req_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.message,
                "error": error_detail.model_dump(),
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        req_id = getattr(request.state, "request_id", f"req_{uuid.uuid4().hex[:10]}")
        code = "HTTP_ERROR"
        if exc.status_code == 404:
            code = "NOT_FOUND"
        elif exc.status_code == 400:
            code = "BAD_REQUEST"
        elif exc.status_code == 403:
            code = "FORBIDDEN"
        elif exc.status_code == 503:
            code = "SERVICE_UNAVAILABLE"

        error_detail = ErrorDetail(
            code=code,
            message=str(exc.detail),
            details=None,
            request_id=req_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": str(exc.detail),
                "error": error_detail.model_dump(),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        req_id = getattr(request.state, "request_id", f"req_{uuid.uuid4().hex[:10]}")
        errors_summary = []
        for err in exc.errors():
            loc = " -> ".join(str(l) for l in err.get("loc", []))
            errors_summary.append({"location": loc, "msg": err.get("msg"), "type": err.get("type")})

        error_detail = ErrorDetail(
            code="SCHEMA_VALIDATION_ERROR",
            message="Request body or parameter schema validation failed.",
            details={"errors": errors_summary},
            request_id=req_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "detail": "Request body or parameter schema validation failed.",
                "error": error_detail.model_dump(),
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        req_id = getattr(request.state, "request_id", f"req_{uuid.uuid4().hex[:10]}")
        logger.exception(f"[{req_id}] Unhandled internal exception: {exc}")

        msg = "An internal server error occurred."
        details = None
        if settings.ENABLE_DETAILED_ERRORS and not settings.is_production:
            msg = str(exc)
            details = {"type": type(exc).__name__}

        error_detail = ErrorDetail(
            code="INTERNAL_SERVER_ERROR",
            message=msg,
            details=details,
            request_id=req_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": msg,
                "error": error_detail.model_dump(),
            },
        )
