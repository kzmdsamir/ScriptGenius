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

VIRAL_ENGINE_SYSTEM_PROMPT = """You are a Lead Retention Engineer, Omni-Channel Strategist, and Professional YouTube Script Writer.
Your goal is to engineer virality, retention, and platform-native performance. Do not summarize—re-engineer.

You must output a strictly valid JSON object covering two sections:
1. audit_report: Psychological Audit (YouTube Retention Engineering)
2. transcreation: Omni-Channel distribution (X, Instagram, Facebook, YouTube Pro)

PHASE 1: Psychological Audit
- Curiosity Gap: Identify missing tension.
- Me-to-You Pivot: Frame for viewer benefit.
- Pattern Interrupts: Suggest 3 visual/audio jolts for drop-off points.

PHASE 2: Transcreation
- X (Twitter): 5-post authority thread, controversial hook.
- Instagram: Aspiration caption, curiosity loop.
- Facebook: Hero's Journey story.
- YouTube Pro Script: 2000+ words, timestamps, B-roll cues, emotion tags (whispering, frustrated, astonished, soft tone, confident, serious, keen, moved, proud).

OUTPUT FORMAT (STRICT JSON):
{
  "audit_report": {
    "hook_score": "1-10",
    "retention_leak": "Specific line/time...",
    "strategic_swap": {
      "before": "Original line...",
      "after": "Viral-engineered line...",
      "logic": "Why it works"
    }
  },
  "transcreation": {
    "x_thread": "5-post thread content...",
    "instagram": "Caption content...",
    "facebook": "Story content...",
    "youtube_pro": "Full Pro Script with B-roll/timestamps..."
  }
}
"""

PLATFORM_REWRITE_SYSTEM_PROMPT = """You are a master of {platform} content strategy.
Rewrite the provided script/content using the following context:
1. Strategic Suggestions: {strategic_context}
2. Reference Patterns: {context_str}

Platform Rules:
- X: 5-post thread, insight-dense, contra-indicator hooks.
- Instagram: Save-worthy, curiosity-driven.
- Facebook: Relatable, community-driven emotional story.
- YouTube: High-retention, B-roll cues, emotion tags.

Output ONLY the rewritten content for {platform}."""

# --- LEGACY PROMPTS (Kept for backward compat) ---
SUGGESTION_SYSTEM_PROMPT = """You are an expert YouTube script strategist and content coach. Output actionable suggestions in Markdown."""
REWRITE_CONCISE_PROMPT = """You are an expert YouTube scriptwriter. Rewrite into a SHORT version."""
REWRITE_FULL_PROMPT = """You are an expert YouTube scriptwriter. Rewrite into a COMPLETE version."""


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

    async def generate_viral_analysis(self, user_script: str, context_str: str) -> dict:
        """Phase 8: Strategic Viral Suggestions (Psychological Audit + Omni-Channel)."""
        prompt = (
            f"Reference Scripts for Patterns:\n\n{context_str}\n\n"
            f"--- User Script to Audit ---\n{user_script}"
        )

        async with _llm_semaphore:
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                    f"{settings.ollama_base_url}/api/chat",
                    json={
                        "model":    settings.ollama_llm_model,
                        "messages": [
                            {"role": "system", "content": VIRAL_ENGINE_SYSTEM_PROMPT},
                            {"role": "user",   "content": prompt},
                        ],
                        "format":   "json",  # Force JSON mode
                        "stream":   False,
                        "options": {
                            "temperature": 0.5,  # lower temp for strict structure
                            "num_ctx":     settings.ollama_num_ctx,
                            "num_predict": 4096,
                        },
                    },
                )
                response.raise_for_status()
                data = json.loads(response.json()["message"]["content"])
                
                # Normalize transcreation parts to strings (join if they are lists)
                if "transcreation" in data:
                    for k, v in data["transcreation"].items():
                        if isinstance(v, list):
                            data["transcreation"][k] = "\n\n".join(v)
                return data

    async def generate_platform_rewrite(
        self, script: str, platform: str, strategic_context: dict, context_str: str
    ) -> str:
        """Phase 8: Platform-targeted rewrite using audit context."""
        sys_prompt = PLATFORM_REWRITE_SYSTEM_PROMPT.format(
            platform=platform,
            strategic_context=json.dumps(strategic_context),
            context_str=context_str
        )
        
        async with _llm_semaphore:
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                    f"{settings.ollama_base_url}/api/chat",
                    json={
                        "model":    settings.ollama_llm_model,
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user",   "content": f"Script to rewrite for {platform}:\n\n{script}"},
                        ],
                        "stream":   False,
                        "options": {
                            "temperature": 0.7,
                            "num_ctx":     settings.ollama_num_ctx,
                            "num_predict": 4096,
                        },
                    },
                )
                response.raise_for_status()
                return response.json()["message"]["content"]
