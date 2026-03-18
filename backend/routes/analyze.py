"""
Analyze + Rewrite API Routes

POST /analyze  — Analyze a script (similarity + AI suggestions)
POST /rewrite  — Rewrite a script (concise | full, stream | non-stream)
"""
import uuid
import json
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from models.schemas import (
    AnalyzeRequest, AnalyzeResponse, SimilarScript, RewriteRequest,
    PlatformRewriteRequest, PlatformRewriteResponse
)
from services.supabase_service import SupabaseService
from services import analyze_service
from services import ollama_service as llm
from services.embedding_service import generate_embedding, get_or_generate_embedding
from core.config import get_settings
from core.limiter import limiter

settings = get_settings()
router = APIRouter(prefix="/analyze", tags=["analyze"])
db = SupabaseService()


# ── POST /api/v1/analyze ──────────────────────────────────────────────────────

@router.post("", response_model=AnalyzeResponse)
@limiter.limit("20/minute")
async def analyze_script(body: AnalyzeRequest, request: Request):
    """
    Analyze a script against the database (20/min).
    Uses Top Scripts as the primary RAG context for AI suggestions.
    """
    # Resolve content
    user_script = body.content
    script_id   = body.script_id

    if not user_script and script_id:
        script = db.get_script_by_id(script_id)
        if not script:
            raise HTTPException(status_code=404, detail="Script not found")
        user_script = script.get("content", "")

    if not user_script:
        raise HTTPException(status_code=400, detail="Provide 'content' or a valid 'script_id'")

    # Generate query embedding (cached if script_id provided)
    try:
        if script_id:
            query_embedding = await get_or_generate_embedding(script_id, user_script)
        else:
            query_embedding = await generate_embedding(user_script)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Embedding failed: {str(e)}")

    # Get RAG context — Top Scripts only (with fallback)
    context_scripts, used_top_only = analyze_service.get_rag_context(query_embedding)
    top_scripts_used = [str(s["id"]) for s in context_scripts if s.get("is_top_script")]

    # Build similar scripts response (top_k from all scripts for display)
    all_candidates = db.match_scripts(
        query_embedding, match_count=settings.similarity_candidate_count
    )
    ranked_all = analyze_service.score_and_rank(
        query_embedding, all_candidates, top_k=body.top_k
    )

    similar_scripts_response = [
        SimilarScript(
            id=str(s["id"]),
            title=s.get("title", ""),
            hook=s.get("hook"),
            category=s.get("category", "Other"),
            performance_score=int(s.get("performance_score") or 0),
            views=int(s.get("views") or 0),
            engagement_rate=float(s.get("engagement_rate") or 0),
            similarity=s.get("similarity", 0.0),
            hybrid_score=s.get("hybrid_score", 0.0),
            is_top_script=bool(s.get("is_top_script", False)),
        )
        for s in ranked_all
    ]

    # Phase 8: Strategic Viral Analysis
    viral_analysis = None
    if body.include_suggestions:
        try:
            ctx_str = analyze_service.build_context_string(context_scripts)
            # Generate both legacy suggestions AND the new viral audit if script qualifies?
            # For now, let's keep suggestions for backward compat and add viral_analysis.
            suggestions = await llm.generate_suggestions(user_script, ctx_str)
            
            # The user requested specific "Strategic Suggestions" output
            viral_analysis = await llm.OllamaService().generate_viral_analysis(user_script, ctx_str)
        except Exception as e:
            suggestions = f"Analysis failed: {str(e)}"

    return AnalyzeResponse(
        analysis_id=str(uuid.uuid4()),
        suggestions=suggestions,
        similar_scripts=similar_scripts_response,
        top_scripts_used=top_scripts_used,
        viral_analysis=viral_analysis
    )


# ── POST /api/v1/analyze/rewrite/platform ─────────────────────────────────────

@router.post("/rewrite/platform", response_model=PlatformRewriteResponse)
@limiter.limit("10/minute")
async def rewrite_platform(body: PlatformRewriteRequest, request: Request):
    """
    Rewrite content for a specific platform (X, IG, FB, YT) using viral context.
    """
    user_script = body.script_content
    if not user_script and body.script_id:
        script = db.get_script_by_id(body.script_id)
        if not script:
            raise HTTPException(status_code=404, detail="Script not found")
        user_script = script.get("content", "")

    if not user_script:
        raise HTTPException(status_code=400, detail="Script content missing")

    # Get RAG context for patterns
    try:
        embedding = await generate_embedding(user_script)
        context_scripts, _ = analyze_service.get_rag_context(embedding)
        ctx_str = analyze_service.build_context_string(context_scripts)
    except Exception:
        ctx_str = "" # Fallback to no context

    try:
        rewritten = await llm.OllamaService().generate_platform_rewrite(
            user_script,
            body.platform,
            body.strategic_context or {},
            ctx_str
        )
        return PlatformRewriteResponse(platform=body.platform, content=rewritten)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Platform rewrite failed: {str(e)}")


# ── POST /api/v1/analyze/rewrite ──────────────────────────────────────────────
# Moved rewrite under analyze or kept as /rewrite? Spec says /api/v1/rewrite
# I will keep the router prefix as /analyze and define /rewrite as a separate router if needed,
# but for now I'll just change the router in main.py to handle it.

@router.post("/rewrite")
@limiter.limit("5/minute")
async def rewrite_script(body: RewriteRequest, request: Request):
    """
    Rewrite a script using qwen3:8b + Top Scripts RAG context (5/min).
    Supports streaming (SSE) and non-streaming JSON responses.
    """
    # Resolve content
    user_script = body.script_content
    if not user_script and body.script_id:
        script = db.get_script_by_id(body.script_id)
        if not script:
            raise HTTPException(status_code=404, detail="Script not found")
        user_script = script.get("content", "")

    if not user_script:
        raise HTTPException(status_code=400, detail="Provide 'script_content' or a valid 'script_id'")

    if body.rewrite_mode not in ("concise", "full"):
        raise HTTPException(status_code=400, detail="rewrite_mode must be 'concise' or 'full'")

    # Generate embedding for RAG
    try:
        if body.script_id:
            query_embedding = await get_or_generate_embedding(body.script_id, user_script)
        else:
            query_embedding = await generate_embedding(user_script)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Embedding failed: {str(e)}")

    # Get RAG context
    context_scripts, _ = analyze_service.get_rag_context(query_embedding)
    ctx_str = analyze_service.build_context_string(context_scripts)

    # Streaming response
    if body.stream:
        return StreamingResponse(
            llm.stream_rewrite(
                user_script,
                ctx_str,
                rewrite_mode=body.rewrite_mode,
                custom_instructions=body.custom_instructions,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control":              "no-cache",
                "X-Accel-Buffering":          "no",
            },
        )

    # Non-streaming response
    try:
        rewritten = await llm.generate_rewrite(
            user_script,
            ctx_str,
            rewrite_mode=body.rewrite_mode,
            custom_instructions=body.custom_instructions,
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Rewrite failed: {str(e)}")

    top_scripts_used = [str(s["id"]) for s in context_scripts if s.get("is_top_script")]

    return {
        "rewrite_id":        str(uuid.uuid4()),
        "rewrite_mode":      body.rewrite_mode,
        "rewritten_script":  rewritten,
        "model_used":        llm.settings.ollama_llm_model,
        "top_scripts_used":  top_scripts_used,
    }
