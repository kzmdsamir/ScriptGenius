from fastapi import APIRouter, HTTPException, Request, Depends
from typing import List, Optional
from models.schemas import RewriteSaveRequest, RewrittenScriptResponse, StrategicSuggestionsResponse
from services.supabase_service import SupabaseService
from core.limiter import limiter
from core.auth import get_api_key

router = APIRouter(prefix="/rewrite", tags=["rewrites"])
db = SupabaseService()

@router.post("/save", response_model=RewrittenScriptResponse, dependencies=[Depends(get_api_key)])
@limiter.limit("20/minute")
async def save_rewrite(body: RewriteSaveRequest, request: Request):
    """
    Save an AI-rewritten script along with its Strategic Suggestions (20/min).
    """
    try:
        result = db.create_rewritten_script(
            data={
                "script_id": str(body.script_id) if body.script_id else None,
                "title": body.title,
                "content": body.content,
                "rewrite_mode": body.rewrite_mode,
                "platform": body.platform
            },
            suggestions=body.strategic_suggestions
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save rewrite: {str(e)}")

@router.get("/list", response_model=List[RewrittenScriptResponse], dependencies=[Depends(get_api_key)])
@limiter.limit("50/minute")
async def list_rewrites(request: Request):
    """
    List all saved AI-rewritten scripts (50/min).
    """
    return db.get_all_rewritten_scripts()

@router.get("/{rewrite_id}/strategic-suggestions", response_model=StrategicSuggestionsResponse, dependencies=[Depends(get_api_key)])
@limiter.limit("100/minute")
async def get_suggestions(rewrite_id: str, request: Request):
    """
    Fetch the historical strategic suggestions linked to a specific rewrite (100/min).
    """
    result = db.get_suggestions_for_rewrite(rewrite_id)
    if not result:
        raise HTTPException(status_code=404, detail="Suggestions not found for this rewrite")
    return result
