"""
Ollama Service — qwen3:8b for suggestions + rewrites.
All model names and parameters are config-driven (pydantic-settings).
Supports streaming (SSE) and non-streaming modes.
"""
import httpx
import asyncio
import json
from typing import AsyncIterator, Optional
from core.config import get_settings

settings = get_settings()

# ── Concurrency guard — max 2 parallel LLM requests to prevent VRAM OOM ──────
_llm_semaphore = asyncio.Semaphore(2)

# ── System prompts ─────────────────────────────────────────────────────────────
SUGGESTION_SYSTEM_PROMPT = """You are an expert YouTube script strategist and content coach with deep knowledge of creator psychology, audience retention, and viral hook mechanics.

You will receive:
1. Several high-performing reference scripts (marked as Top Scripts where applicable)
2. A user's script to improve

Your task: analyze structural, narrative, and engagement differences. Output ONLY actionable, specific suggestions using this exact format:

## [Section Title]
- [Specific, actionable insight referencing the user's actual script]
> **Key Insight:** [One-line critical takeaway]

Use **bold** to emphasize the most important improvements.
Never give generic advice. Always reference specific lines or patterns from the user's script.
Separate each section with ---
Be concise, direct, and creator-focused."""

REWRITE_CONCISE_PROMPT = """You are an expert YouTube scriptwriter. Rewrite the user's script into a SHORT, punchy, hook-first version using patterns from the provided Top Script references.

Rules:
- Keep the user's core message intact
- Open with a strong curiosity gap or bold statement hook
- Use short punchy sentences. High energy throughout.
- Strong CTA at the end
- Output ONLY the rewritten script — no explanations, no metadata, no headings."""

REWRITE_FULL_PROMPT = """You are an expert YouTube scriptwriter. Rewrite the user's script into a COMPLETE, expanded version using structural and stylistic patterns from the provided Top Script references.

Rules:
- Preserve the user's core message and topic
- Optimize for: hook strength, pacing, retention loops, and CTA placement
- Use the narrative structure from the reference scripts
- Output ONLY the rewritten script — no explanations, no metadata, no headings."""


# ── Embedding (kept here for backward compat — use embedding_service for new code) ───
async def generate_embedding(text: str) -> list[float]:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url}/api/embeddings",
            json={"model": settings.ollama_embed_model, "prompt": text},
        )
        response.raise_for_status()
        return response.json()["embedding"]


# ── Suggestions (non-streaming) ────────────────────────────────────────────────
async def generate_suggestions(user_script: str, context_str: str) -> str:
    """Generate Markdown-formatted AI suggestions using qwen3:8b."""
    prompt = (
        f"Reference Scripts:\n\n{context_str}\n\n"
        f"--- Your Script ---\n{user_script}"
    )

    async with _llm_semaphore:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/chat",
                json={
                    "model":          settings.ollama_llm_model,
                    "messages": [
                        {"role": "system", "content": SUGGESTION_SYSTEM_PROMPT},
                        {"role": "user",   "content": prompt},
                    ],
                    "stream":         False,
                    "options": {
                        "temperature":    settings.ollama_temperature,
                        "num_ctx":        settings.ollama_num_ctx,
                        "num_predict":    settings.ollama_num_predict,
                        "repeat_penalty": 1.1,
                        "top_p":          0.9,
                    },
                },
            )
            response.raise_for_status()
            return response.json()["message"]["content"]


# ── Rewrite (streaming SSE) ────────────────────────────────────────────────────
async def stream_rewrite(
    user_script: str,
    context_str: str,
    rewrite_mode: str = "concise",
    custom_instructions: Optional[str] = None,
) -> AsyncIterator[str]:
    """
    Stream a script rewrite via Ollama and yield SSE-formatted data chunks.
    Yields strings ready to be sent as Server-Sent Events.
    """
    system_prompt = (
        REWRITE_CONCISE_PROMPT if rewrite_mode == "concise" else REWRITE_FULL_PROMPT
    )
    if custom_instructions:
        system_prompt += f"\n\nAdditional instructions: {custom_instructions}"

    prompt = (
        f"Reference Scripts:\n\n{context_str}\n\n"
        f"--- User's Script to Rewrite ---\n{user_script}"
    )

    # Yield progress stages before generation starts
    yield f"data: {json.dumps({'stage': 'analyzing', 'progress': 20, 'chunk': None})}\n\n"
    await asyncio.sleep(0.05)
    yield f"data: {json.dumps({'stage': 'retrieving_references', 'progress': 50, 'chunk': None})}\n\n"
    await asyncio.sleep(0.05)

    token_count = 0
    async with _llm_semaphore:
        async with httpx.AsyncClient(timeout=300.0) as client:
            async with client.stream(
                "POST",
                f"{settings.ollama_base_url}/api/chat",
                json={
                    "model":    settings.ollama_llm_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user",   "content": prompt},
                    ],
                    "stream":   True,
                    "options": {
                        "temperature":    0.65,     # slightly more creative for rewrites
                        "num_ctx":        settings.ollama_num_ctx,
                        "num_predict":    4096,
                        "repeat_penalty": 1.1,
                    },
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        data = json.loads(line)
                        chunk = data.get("message", {}).get("content", "")
                        if chunk:
                            token_count += 1
                            progress = min(50 + int(token_count / 10), 95)
                            yield f"data: {json.dumps({'stage': 'generating', 'progress': progress, 'chunk': chunk})}\n\n"
                        if data.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue

    yield f"data: {json.dumps({'stage': 'done', 'progress': 100, 'chunk': None, 'total_tokens': token_count, 'rewrite_mode': rewrite_mode})}\n\n"


# ── Rewrite (non-streaming) ────────────────────────────────────────────────────
async def generate_rewrite(
    user_script: str,
    context_str: str,
    rewrite_mode: str = "concise",
    custom_instructions: Optional[str] = None,
) -> str:
    """Non-streaming rewrite — collects and returns full text."""
    system_prompt = (
        REWRITE_CONCISE_PROMPT if rewrite_mode == "concise" else REWRITE_FULL_PROMPT
    )
    if custom_instructions:
        system_prompt += f"\n\nAdditional instructions: {custom_instructions}"

    prompt = (
        f"Reference Scripts:\n\n{context_str}\n\n"
        f"--- User's Script to Rewrite ---\n{user_script}"
    )

    async with _llm_semaphore:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{settings.ollama_base_url}/api/chat",
                json={
                    "model":    settings.ollama_llm_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user",   "content": prompt},
                    ],
                    "stream":   False,
                    "options": {
                        "temperature":    0.65,
                        "num_ctx":        settings.ollama_num_ctx,
                        "num_predict":    4096,
                        "repeat_penalty": 1.1,
                    },
                },
            )
            response.raise_for_status()
            return response.json()["message"]["content"]


# ── Legacy helpers (kept for backward compat with existing analyze route) ─────
class OllamaService:
    """Legacy wrapper — new code should call module-level functions directly."""

    def __init__(self):
        self.base_url    = settings.ollama_base_url
        self.embed_model = settings.ollama_embed_model
        self.chat_model  = settings.ollama_llm_model

    async def generate_embedding(self, text: str) -> list[float]:
        return await generate_embedding(text)

    def cosine_similarity(self, vec1, vec2) -> float:
        import numpy as np
        v1 = np.array([float(x) for x in vec1], dtype=np.float64)
        v2 = np.array([float(x) for x in vec2], dtype=np.float64)
        denom = float(np.linalg.norm(v1) * np.linalg.norm(v2))
        return float(np.dot(v1, v2) / denom) if denom > 0 else 0.0

    async def find_similar_scripts(self, query_embedding, scripts, top_k=5):
        from services.analyze_service import score_and_rank
        return score_and_rank(query_embedding, scripts, top_k=top_k)

    async def generate_suggestions(self, query, similar_scripts):
        from services.analyze_service import build_context_string
        ctx = build_context_string(similar_scripts)
        return await generate_suggestions(query, ctx)

    async def rewrite_with_rag(self, query, similar_scripts):
        from services.analyze_service import build_context_string
        ctx = build_context_string(similar_scripts)
        return await generate_rewrite(query, ctx, rewrite_mode="full")
