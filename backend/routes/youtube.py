"""
YouTube Ingestion API Routes
POST /youtube/ingest  — Submit URLs
GET  /youtube/jobs    — List jobs
GET  /youtube/jobs/{id}  — Get job status
DELETE /youtube/jobs/{id}  — Cancel/delete job
"""
import asyncio
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from pydantic import BaseModel, HttpUrl

from services import ingestion_job_service as job_svc
from services.youtube_service import ingest_youtube_url
from services.embedding_service import generate_embedding
from services.supabase_service import SupabaseService
from core.limiter import limiter

router = APIRouter(prefix="/youtube", tags=["youtube"])
db = SupabaseService()

# Global semaphore to limit concurrent Whisper/yt-dlp tasks
CONCURRENCY_SEMAPHORE = asyncio.Semaphore(2)


# ── Request / Response models ────────────────────────────────────────────────

class IngestRequest(BaseModel):
    urls: list[str]
    auto_promote: bool = False


class JobStatusResponse(BaseModel):
    job_id: str
    url: str
    status: str
    source: Optional[str] = None
    progress: int
    script_id: Optional[str] = None
    video_meta: Optional[dict] = None
    error_msg: Optional[str] = None
    created_at: str
    updated_at: str


# ── Background worker ────────────────────────────────────────────────────────

async def _run_ingestion(job_id: str, url: str, auto_promote: bool):
    """Background task: run the full ingestion pipeline for one URL."""

    async with CONCURRENCY_SEMAPHORE:
        try:
            # Mark as processing
            job_svc.update_job(job_id, status="processing", progress=10)

            result = await ingest_youtube_url(url)

            if result["error_msg"] or not result.get("transcript"):
                job_svc.update_job(
                    job_id,
                    status="failed",
                    progress=0,
                    error_msg=result["error_msg"] or "No transcript produced",
                    video_meta=result.get("video_meta"),
                )
                return

            job_svc.update_job(job_id, progress=50, video_meta=result["video_meta"])

            # Build script record
            meta = result["video_meta"]
            script_data = {
                "title": meta.get("title", "Untitled"),
                "content": result["transcript"],
                "hook": result["transcript"][:200] if result["transcript"] else "",
                "category": "YouTube",
                "performance_score": 50,
                "views": meta.get("views", 0),
                "engagement_rate": 0.03,
                "source": result["source"],
                "is_top_script": auto_promote,
            }

            # Save script to DB
            script = db.create_script(script_data)
            script_id = str(script["id"])

            job_svc.update_job(job_id, progress=70, script_id=script_id)

            # Generate and store embedding
            try:
                embedding = await generate_embedding(result["transcript"])
                db.update_script_embedding(script_id, embedding)
                job_svc.update_job(job_id, status="done", progress=100, script_id=script_id)
            except Exception as e:
                # Script saved, embedding failed — still mark as done (degraded)
                job_svc.update_job(
                    job_id,
                    status="done",
                    progress=100,
                    script_id=script_id,
                    error_msg=f"Embedding failed: {str(e)} — script saved without embedding",
                )
        except Exception as e:
            # Fatal error in ingestion pipeline logic
            job_svc.update_job(
                job_id,
                status="failed",
                progress=0,
                error_msg=f"Unexpected pipeline error: {str(e)}"
            )


# ── Route handlers ────────────────────────────────────────────────────────────

@router.post("/ingest", status_code=202)
@limiter.limit("10/minute")
async def ingest_urls(request_body: IngestRequest, background_tasks: BackgroundTasks, request: Request):
    """Submit one or more YouTube URLs for ingestion (10/min)."""
    if not request_body.urls:
        raise HTTPException(status_code=400, detail="No URLs provided")
    if len(request_body.urls) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 URLs per request")

    jobs = []
    for url in request_body.urls:
        url = url.strip()
        if not url:
            continue
        job = job_svc.create_job(url)
        background_tasks.add_task(_run_ingestion, str(job["id"]), url, request_body.auto_promote)
        jobs.append({"job_id": str(job["id"]), "url": url, "status": "queued"})

    return {"jobs": jobs, "total": len(jobs)}


@router.get("/jobs", response_model=dict)
@limiter.limit("50/minute")
async def list_jobs(
    request: Request,
    status: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """List all ingestion jobs with optional status filter (50/min)."""
    jobs, total = job_svc.list_jobs(status=status, limit=limit, offset=offset)
    # Serialize UUIDs and datetimes
    serialized = []
    for j in jobs:
        j["id"] = str(j["id"])
        if j.get("script_id"):
            j["script_id"] = str(j["script_id"])
        if j.get("created_at"):
            j["created_at"] = j["created_at"].isoformat()
        if j.get("updated_at"):
            j["updated_at"] = j["updated_at"].isoformat()
        serialized.append(j)
    return {"jobs": serialized, "total": total, "limit": limit, "offset": offset}


@router.get("/jobs/{job_id}")
@limiter.limit("100/minute")
async def get_job(job_id: str, request: Request):
    """Get the status and metadata of a specific ingestion job (100/min)."""
    job = job_svc.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job["id"] = str(job["id"])
    if job.get("script_id"):
        job["script_id"] = str(job["script_id"])
    if job.get("created_at"):
        job["created_at"] = job["created_at"].isoformat()
    if job.get("updated_at"):
        job["updated_at"] = job["updated_at"].isoformat()
    return job


@router.delete("/jobs/{job_id}")
@limiter.limit("10/minute")
async def delete_job(job_id: str, request: Request):
    """Cancel a queued job or delete a completed job record (10/min)."""
    deleted = job_svc.delete_job(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"deleted": True}
