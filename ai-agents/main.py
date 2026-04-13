"""
HRM+ AI Agent Service — FastAPI main entry point
Port: 8001
All agent endpoints are registered here.

DO NOT add business logic here — only router registration and middleware.
Each agent lives in its own file under agents/.
"""

import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Load .env from project root (one level up from ai-agents/)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from core.supabase_client import get_supabase_client
from agents.felix import router as felix_router
from agents.lena import router as lena_router
from agents.aria import router as aria_router
from agents.petra import router as petra_router
from agents.nova import router as nova_router
from agents.hera import router as hera_router
from agents.plex import router as plex_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("HRM+ Agent service starting up...")
    # Verify Anthropic API key is accessible
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    logger.info("All agents ready.")
    yield
    logger.info("HRM+ Agent service shutting down.")


app = FastAPI(
    title="HRM+ AI Agent Service",
    description="AI agents for the HRM+ platform. Internal service — not public-facing.",
    version="1.0.0",
    docs_url="/docs",      # disable in production: docs_url=None
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
# Only Django backend should call this service
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:8000").split(","),
    allow_credentials=True,
    allow_methods=["POST", "GET"],
    allow_headers=["Authorization", "Content-Type", "X-Agent-Secret"],
)

# ─── Security: shared secret between Django and FastAPI ─────────────────────
AGENT_SECRET = os.getenv("AGENT_SERVICE_SECRET", "dev-secret-change-in-production")

@app.middleware("http")
async def verify_agent_secret(request: Request, call_next):
    """
    All requests must include X-Agent-Secret header matching Django's secret.
    This prevents direct external calls to the agent service.
    """
    if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
        return await call_next(request)
    secret = request.headers.get("X-Agent-Secret")
    if secret != AGENT_SECRET:
        return JSONResponse(status_code=403, content={"detail": "Forbidden"})
    return await call_next(request)


# ─── Routers ──────────────────────────────────────────────────────────────────
app.include_router(felix_router, prefix="/agents/felix", tags=["FELIX"])
app.include_router(lena_router, prefix="/agents/lena", tags=["LENA"])
app.include_router(aria_router, prefix="/agents/aria", tags=["ARIA"])
app.include_router(petra_router, prefix="/agents/petra", tags=["PETRA"])
app.include_router(nova_router, prefix="/agents/nova", tags=["NOVA"])
app.include_router(hera_router, prefix="/agents/hera", tags=["HERA"])
app.include_router(plex_router, prefix="/agents/plex", tags=["PLEX"])


# ─── Health ───────────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "agents": ["felix", "lena", "aria", "petra", "nova", "hera", "plex"],
        "version": "1.0.0"
    }
