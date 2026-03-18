"""
Scripts CRUD + Promote API Routes

GET    /api/scripts          — List all scripts (with optional filters)
GET    /api/scripts/top      — List Top Scripts only (sorted by hybrid_score)
GET    /api/scripts/{id}     — Get single script
POST   /api/scripts          — Create new script
PUT    /api/scripts/{id}     — Update script
DELETE /api/scripts/{id}     — Delete script
PATCH  /api/scripts/{id}/promote  — Promote / demote as Top Script
"""
import asyncio
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, BackgroundTasks, Request
from fastapi.responses import PlainTextResponse

from models.schemas import ScriptCreate, ScriptUpdate, ScriptResponse, PromoteRequest
from services.supabase_service import SupabaseService
from services.embedding_service import get_or_generate_embedding
from core.limiter import limiter

router = APIRouter(prefix="/scripts", tags=["scripts"])
db = SupabaseService()


# ── Background: generate/refresh embedding after create/update ────────────────
async def _embed_in_background(script_id: str, content: str):
    try:
        embedding = await get_or_generate_embedding(script_id, content)
        db.update_script_embedding(script_id, embedding)
    except Exception:
        pass  # embedding failure is non-fatal — script is already saved


# ── GET /api/scripts ──────────────────────────────────────────────────────────
@router.get("", response_model=list[ScriptResponse])
@limiter.limit("100/minute")
async def get_scripts(
    request: Request,
    is_top_script: Optional[bool] = Query(None),
):
    """List all scripts. Filter to Top Scripts with ?is_top_script=true (100/min)."""
    return db.get_all_scripts(is_top_script=is_top_script)


# ── GET /api/v1/scripts/top ───────────────────────────────────────────────────
@router.get("/top", response_model=list[ScriptResponse])
@limiter.limit("100/minute")
async def get_top_scripts(request: Request):
    """Return curated Top Scripts sorted by hybrid_score (100/min)."""
    return db.get_all_scripts(is_top_script=True)


# ── GET /api/v1/scripts/{id} ───────────────────────────────────────────────────
@router.get("/{script_id}", response_model=ScriptResponse)
@limiter.limit("100/minute")
async def get_script(script_id: str, request: Request):
    script = db.get_script_by_id(script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    return script


# ── POST /api/v1/scripts ──────────────────────────────────────────────────────
@router.post("", response_model=ScriptResponse, status_code=201)
@limiter.limit("20/minute")
async def create_script(script: ScriptCreate, background_tasks: BackgroundTasks, request: Request):
    data   = script.model_dump()
    result = db.create_script(data)
    # Generate embedding asynchronously so the response is returned immediately
    if result.get("content"):
        background_tasks.add_task(
            _embed_in_background, str(result["id"]), result["content"]
        )
    return result


# ── PUT /api/v1/scripts/{id} ──────────────────────────────────────────────────
@router.put("/{script_id}", response_model=ScriptResponse)
@limiter.limit("20/minute")
async def update_script(
    script_id: str, script: ScriptUpdate, background_tasks: BackgroundTasks, request: Request
):
    data   = script.model_dump(exclude_unset=True)
    result = db.update_script(script_id, data)
    if not result:
        raise HTTPException(status_code=404, detail="Script not found")
    # Re-embed if content changed
    if "content" in data and data["content"]:
        background_tasks.add_task(
            _embed_in_background, script_id, data["content"]
        )
    return result


# ── DELETE /api/v1/scripts/{id} ──────────────────────────────────────────────
@router.delete("/{script_id}")
@limiter.limit("10/minute")
async def delete_script(script_id: str, request: Request):
    success = db.delete_script(script_id)
    if not success:
        raise HTTPException(status_code=404, detail="Script not found")
    return {"deleted": True, "id": script_id}


# ── PATCH /api/v1/scripts/{id}/promote ───────────────────────────────────────
@router.patch("/{script_id}/promote")
@limiter.limit("10/minute")
async def promote_script(script_id: str, body: PromoteRequest, request: Request):
    """
    Promote or demote a script as a Top Script (10/min).
    """
    result = db.promote_script(script_id, body.is_top_script)
    if not result:
        raise HTTPException(status_code=404, detail="Script not found")
    return {
        "id":            str(result["id"]),
        "is_top_script": result["is_top_script"],
        "hybrid_score":  result["hybrid_score"],
        "promoted_at":   result["promoted_at"].isoformat() if result.get("promoted_at") else None,
    }


# ── GET /api/v1/scripts/{id}/export ──────────────────────────────────────────
@router.get("/{script_id}/export")
@limiter.limit("20/minute")
async def export_script(script_id: str, request: Request, format: str = Query("txt", regex="^(txt|md)$")):
    """Export a script as plain text or Markdown with YAML front matter."""
    script = db.get_script_by_id(script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")

    title   = script.get("title", "Untitled")
    content = script.get("content", "")
    slug    = title.lower().replace(" ", "-")[:50]

    if format == "md":
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        body = (
            f"---\n"
            f"title: {title}\n"
            f"category: {script.get('category', 'Other')}\n"
            f"views: {script.get('views', 0)}\n"
            f"performance_score: {script.get('performance_score', 0)}\n"
            f"is_top_script: {str(script.get('is_top_script', False)).lower()}\n"
            f"exported_at: {now}\n"
            f"---\n\n"
            f"# {title}\n\n{content}"
        )
        media_type = "text/markdown"
        filename   = f"{slug}.md"
    else:
        body       = f"{title}\n{'=' * len(title)}\n\n{content}"
        media_type = "text/plain"
        filename   = f"{slug}.txt"

    return PlainTextResponse(
        content=body,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
