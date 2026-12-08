"""Oceania - AI-Powered Ocean Intelligence Platform.

Main FastAPI Application Entrypoint with production middleware and exception handlers.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.core.middleware import register_exception_handlers, request_tracking_middleware
from app.api.health import router as health_router
from app.api.copernicus import router as copernicus_router
from app.api.argo import router as argo_router
from app.api.analytics import router as analytics_router
from app.api.query import router as query_router
from app.api.export import router as export_router
from app.api.chat import router as chat_router

# Initialize FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Oceania AI-Powered Ocean Intelligence Platform",
    docs_url="/docs" if not settings.is_production else None,
    redoc_url="/redoc" if not settings.is_production else None,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request tracking and latency middleware
app.middleware("http")(request_tracking_middleware)

# Global uniform JSON error handlers
register_exception_handlers(app)

# Mount static asset directory
if settings.STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(settings.STATIC_DIR)), name="static")

# Jinja2 template setup
templates = Jinja2Templates(directory=str(settings.TEMPLATES_DIR))

# Include API Routers
app.include_router(health_router)
app.include_router(copernicus_router)
app.include_router(argo_router)
app.include_router(analytics_router)
app.include_router(query_router)
app.include_router(export_router)
app.include_router(chat_router)


@app.get("/", response_class=HTMLResponse, summary="Oceania Application Shell")
async def root(request: Request):
    """Serve the primary interactive application shell."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "stage": "Production Hardened — Global Ocean Intelligence",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
