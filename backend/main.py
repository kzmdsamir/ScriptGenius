from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv

from core.config import get_settings
from core.auth import get_api_key
from core.limiter import limiter
from core.exceptions import rate_limit_handler, global_exception_handler
from routes import scripts, analyze, youtube, rewrites

load_dotenv()
settings = get_settings()

app = FastAPI(
    title="ScriptGenius AI API",
    description="AI-Powered Script Intelligence Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Set Limiter on App
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)
# Generic exception handler omitted for now to allow easier debugging during dev
# app.add_exception_handler(Exception, global_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Run maintenance tasks on startup."""
    from services.ingestion_job_service import fail_stale_jobs
    count = fail_stale_jobs()
    if count > 0:
        print(f"Startup: Cleaned up {count} stale ingestion jobs.")

# ── Routers (Versioned) ────────────────────────────────────────────────────────
# Apply API Key dependency to all v1 routes
v1_dependencies = [Depends(get_api_key)]

app.include_router(
    scripts.router, 
    prefix=f"/api/{settings.api_version}", 
    dependencies=v1_dependencies
)
app.include_router(
    analyze.router, 
    prefix=f"/api/{settings.api_version}", 
    dependencies=v1_dependencies
)
app.include_router(
    youtube.router, 
    prefix=f"/api/{settings.api_version}", 
    dependencies=v1_dependencies
)
app.include_router(
    rewrites.router, 
    prefix=f"/api/{settings.api_version}", 
    dependencies=v1_dependencies
)


# ── Health endpoints ──────────────────────────────────────────────────────────
@app.get("/api/health", tags=["health"])
async def health_check():
    """Basic health check — verify service is up (Open to public)."""
    import httpx
    from core.database import get_cursor

    services = {}

    # Database
    try:
        with get_cursor(commit=False) as cur:
            cur.execute("SELECT 1")
        services["database"] = "ok"
    except Exception as e:
        services["database"] = f"error: {str(e)}"

    # Ollama LLM
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(f"{settings.ollama_base_url}/api/tags")
        services["ollama"] = "ok" if r.status_code == 200 else "error"
    except Exception:
        services["ollama"] = "unreachable"

    overall = "ok" if all(v == "ok" for v in services.values()) else "degraded"

    return {
        "status": overall,
        "services": services,
        "version": "1.0.0",
        "models": {
            "llm": settings.ollama_llm_model,
            "embed": settings.ollama_embed_model,
        },
    }


@app.get(f"/api/{settings.api_version}/health/jobs", tags=["health"])
@limiter.limit("10/minute")
async def job_health(request: Request):
    """Return ingestion job queue statistics (Requires Auth + Rate Limit)."""
    from core.database import get_cursor
    from datetime import datetime, timedelta

    with get_cursor(commit=False) as cur:
        cur.execute("""
            SELECT
                COUNT(*) FILTER (WHERE status = 'queued')     AS queued,
                COUNT(*) FILTER (WHERE status = 'processing') AS processing,
                COUNT(*) FILTER (WHERE status = 'done'
                    AND created_at >= NOW() - INTERVAL '24 hours') AS done_last_24h,
                COUNT(*) FILTER (WHERE status = 'failed'
                    AND created_at >= NOW() - INTERVAL '24 hours') AS failed_last_24h,
                COUNT(*) FILTER (WHERE created_at >= NOW() - INTERVAL '24 hours') AS total_last_24h
            FROM ingestion_jobs
        """)
        stats = dict(cur.fetchone())

    total = stats["total_last_24h"] or 1
    failure_rate = round((stats["failed_last_24h"] / total) * 100, 1)

    return {
        "queued": stats["queued"],
        "processing": stats["processing"],
        "done_last_24h": stats["done_last_24h"],
        "failed_last_24h": stats["failed_last_24h"],
        "failure_rate_percent": failure_rate,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
