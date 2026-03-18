"""
Embedding Service — nomic-embed-text via Ollama.
Handles generation, caching (DB-backed), and batch processing.
"""
import asyncio
import httpx
from core.config import get_settings
from core.database import get_cursor

settings = get_settings()


async def generate_embedding(text: str) -> list[float]:
    """Generate a 768-dimensional embedding for the given text."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url}/api/embeddings",
            json={"model": settings.ollama_embed_model, "prompt": text},
        )
        response.raise_for_status()
        return response.json()["embedding"]


async def get_or_generate_embedding(script_id: str, content: str) -> list[float]:
    """
    Return cached embedding from DB if present, otherwise generate and persist.
    This prevents re-embedding the same script content on repeated analysis calls.
    """
    # Check DB first
    with get_cursor(commit=False) as cur:
        cur.execute(
            "SELECT embedding::text FROM scripts WHERE id = %s AND embedding IS NOT NULL",
            (script_id,),
        )
        row = cur.fetchone()

    if row and row["embedding"]:
        import json
        raw = row["embedding"]
        if isinstance(raw, str):
            # pgvector returns '[x,y,z,...]' format
            return [float(x) for x in raw.strip("[]").split(",")]
        return [float(x) for x in raw]

    # Generate fresh embedding
    embedding = await generate_embedding(content)

    # Persist to DB
    with get_cursor() as cur:
        cur.execute(
            "UPDATE scripts SET embedding = %s::vector WHERE id = %s",
            (str(embedding), script_id),
        )

    return embedding


async def generate_embeddings_batch(
    items: list[tuple[str, str]]
) -> list[tuple[str, list[float]]]:
    """
    Batch-generate embeddings for (script_id, content) pairs.
    Uses asyncio.gather with a semaphore to limit concurrency (max 5 at a time).
    """
    semaphore = asyncio.Semaphore(5)

    async def _embed_one(script_id: str, content: str):
        async with semaphore:
            embedding = await generate_embedding(content)
            return (script_id, embedding)

    results = await asyncio.gather(*[_embed_one(sid, c) for sid, c in items])
    return list(results)
