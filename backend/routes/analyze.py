from fastapi import APIRouter, HTTPException

from models.schemas import AnalyzeRequest, AnalyzeResponse, SimilarScript
from services.supabase_service import SupabaseService
from services.ollama_service import OllamaService

router = APIRouter(prefix="/api", tags=["analyze"])
supabase_service = SupabaseService()
ollama_service = OllamaService()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_script(request: AnalyzeRequest):
    print(f"Analyze request received: {request.content[:50]}...")
    raw_scripts = supabase_service.get_scripts_with_embeddings()
    print(f"Got {len(raw_scripts)} scripts")
    
    if not raw_scripts:
        return AnalyzeResponse(
            suggestions="No scripts with embeddings found. Please add scripts to your database first.",
            similar_scripts=[]
        )

    scripts = []
    for s in raw_scripts:
        d = dict(s)
        if 'embedding' in d and d['embedding']:
            d['embedding'] = d['embedding']
            scripts.append(d)
    
    try:
        query_embedding = await ollama_service.generate_embedding(request.content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate embedding: {str(e)}")

    similar = await ollama_service.find_similar_scripts(
        query_embedding, scripts, top_k=request.top_k
    )

    similar_scripts_response = [
        SimilarScript(
            id=s["id"],
            title=s["title"],
            hook=s.get("hook"),
            category=s.get("category", "Other"),
            performance_score=s.get("performance_score", 0),
            views=s.get("views", 0),
            similarity=s["similarity"],
        )
        for s in similar
    ]

    try:
        suggestions = await ollama_service.generate_suggestions(request.content, similar)
    except Exception as e:
        suggestions = f"Failed to generate suggestions: {str(e)}"

    return AnalyzeResponse(
        suggestions=suggestions,
        similar_scripts=similar_scripts_response
    )


@router.post("/rewrite", response_model=dict)
async def rewrite_script(request: AnalyzeRequest):
    """RAG-based script rewriting using Qwen3"""
    raw_scripts = supabase_service.get_scripts_with_embeddings()
    
    if not raw_scripts:
        return {
            "rewritten_script": "No high-performing scripts found in database. Please add scripts first.",
            "similar_scripts": []
        }

    scripts = []
    for s in raw_scripts:
        d = dict(s)
        if 'embedding' in d and d['embedding']:
            d['embedding'] = d['embedding']
            scripts.append(d)

    try:
        query_embedding = await ollama_service.generate_embedding(request.content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate embedding: {str(e)}")

    similar = await ollama_service.find_similar_scripts(
        query_embedding, scripts, top_k=3
    )

    try:
        rewritten = await ollama_service.rewrite_with_rag(request.content, similar)
    except Exception as e:
        rewritten = f"Failed to rewrite script: {str(e)}"

    return {
        "rewritten_script": rewritten,
        "similar_scripts": similar
    }
