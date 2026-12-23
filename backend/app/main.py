"""ORION FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.middleware.exception_handlers import register_exception_handlers
from app.middleware.logging_middleware import RequestLoggingMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.timeout_middleware import TimeoutMiddleware
from app.routers import (
    analytics,
    assistant,
    auth,
    cleaning,
    comparisons,
    datasets,
    health,
    history,
    predictions,
    reports,
    storytelling,
    users,
    visualizations,
)
from app.utils.logger import configure_logging


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize logging, storage folders, and database tables on startup."""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    settings.ensure_directories()
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the ORION FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title="ORION — AI-Powered Data Storytelling & Analytical Intelligence API",
        version=settings.APP_VERSION,
        description=(
            "ORION ('Connecting the dots. Revealing the unseen.') is a production-oriented "
            "backend platform for automated dataset profiling, data cleaning, statistical & "
            "pattern discovery, Plotly visualizations, Groq-powered natural-language analysis, "
            "data storytelling, predictive machine learning, comparative analytics, and ReportLab PDF reporting."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Security, observability, and performance middleware
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestLoggingMiddleware)
    application.add_middleware(
        RateLimitMiddleware,
        max_requests=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    )
    application.add_middleware(
        TimeoutMiddleware,
        timeout_seconds=settings.REQUEST_TIMEOUT_SECONDS,
    )

    register_exception_handlers(application)

    api_prefix = "/api/v1"
    for router_module in (
        health,
        auth,
        users,
        datasets,
        cleaning,
        analytics,
        visualizations,
        assistant,
        storytelling,
        predictions,
        comparisons,
        reports,
        history,
    ):
        application.include_router(router_module.router, prefix=api_prefix)

    @application.get("/", tags=["System"], summary="ORION API root")
    def root() -> dict[str, str]:
        return {
            "app": settings.APP_NAME,
            "tagline": settings.APP_TAGLINE,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    return application


app = create_app()
