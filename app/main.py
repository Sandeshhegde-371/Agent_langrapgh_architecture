"""
FastAPI Application Factory.

Initializes and configures the FastAPI app with:
- Lifespan management for shared resources
- Middleware (Request-ID, CORS)
- Router registration
- Health check endpoint
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from app.core.config import get_settings
from app.core.logging import setup_logging, RequestIDMiddleware
from app.core.prompt_loader import PromptLoader
from app.core.ollama_client import OllamaClient
from app.services.agent_service import AgentService
from app.services.pipeline_service import PipelineService
from app.api.routes_agents import router as agents_router
from app.api.routes_pipeline import router as pipeline_router

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Startup: Initialize shared resources (OllamaClient, PromptLoader, services).
    Shutdown: Clean up resources.
    """
    settings = get_settings()

    # ── Setup logging ───────────────────────────────────────
    setup_logging(log_level=settings.LOG_LEVEL, log_format=settings.LOG_FORMAT)
    logger.info(
        "app_startup",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
        model=settings.OLLAMA_MODEL,
        prompt_dir=settings.PROMPT_DIR,
    )

    # ── Initialize shared resources ─────────────────────────
    prompt_loader = PromptLoader(
        prompt_dir=settings.PROMPT_DIR,
        cache_ttl=settings.PROMPT_CACHE_TTL,
    )

    ollama_client = OllamaClient(
        base_url=settings.OLLAMA_BASE_URL,
        model=settings.OLLAMA_MODEL,
        timeout=settings.OLLAMA_TIMEOUT,
        max_retries=settings.OLLAMA_MAX_RETRIES,
    )

    # ── Check Ollama connectivity ───────────────────────────
    is_healthy = await ollama_client.health_check()
    if is_healthy:
        logger.info("ollama_connected", base_url=settings.OLLAMA_BASE_URL)
    else:
        logger.warning(
            "ollama_unreachable",
            base_url=settings.OLLAMA_BASE_URL,
            message="Ollama server not reachable — agents will fail until it's available",
        )

    # ── Initialize services ─────────────────────────────────
    agent_service = AgentService(prompt_loader, ollama_client)
    pipeline_service = PipelineService(prompt_loader, ollama_client)

    # ── Attach to app state ─────────────────────────────────
    app.state.prompt_loader = prompt_loader
    app.state.ollama_client = ollama_client
    app.state.agent_service = agent_service
    app.state.pipeline_service = pipeline_service

    # Log available prompts
    available = prompt_loader.list_available()
    logger.info("prompts_available", agents=available, count=len(available))

    logger.info("app_ready", message="AI Agent Framework is ready to serve requests")

    yield  # ── Application is running ───────────────────────

    # ── Shutdown ────────────────────────────────────────────
    logger.info("app_shutdown")
    await ollama_client.close()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Modular AI Agent Framework — "
            "Production-ready microservice for AI-powered test automation. "
            "Agents load prompts from external files and can be called individually or as a pipeline."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── Middleware ───────────────────────────────────────────
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ─────────────────────────────────────────────
    app.include_router(agents_router)
    app.include_router(pipeline_router)

    # ── Health check ────────────────────────────────────────
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Check application and Ollama server health."""
        ollama_ok = False
        try:
            ollama_ok = await app.state.ollama_client.health_check()
        except Exception:
            pass

        prompts = app.state.prompt_loader.list_available()

        return {
            "status": "healthy",
            "app": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "ollama": {
                "connected": ollama_ok,
                "base_url": settings.OLLAMA_BASE_URL,
                "model": settings.OLLAMA_MODEL,
            },
            "prompts": {
                "available": prompts,
                "count": len(prompts),
            },
        }

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "message": f"Welcome to {settings.APP_NAME}",
            "version": settings.APP_VERSION,
            "docs": "/docs",
        }

    return app


# ── Application instance ────────────────────────────────────
app = create_app()
