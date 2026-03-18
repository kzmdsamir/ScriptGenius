"""
Analyze Service — Hybrid scoring engine + Top Scripts RAG context builder.

Formula:
  hybrid_score = (alpha × semantic_sim) + (beta × perf_norm)
  perf_norm    = 0.5×norm(views) + 0.3×norm(engagement_rate) + 0.2×norm(performance_score)
  Top Scripts  → 1.5× boost (capped at 1.0)
"""
import numpy as np
from typing import Optional
from core.config import get_settings
from services.supabase_service import SupabaseService

settings = get_settings()
db = SupabaseService()


# ── Cosine similarity ─────────────────────────────────────────────────────────

def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    v1 = np.array(vec1, dtype=np.float64)
    v2 = np.array(vec2, dtype=np.float64)
    denom = np.linalg.norm(v1) * np.linalg.norm(v2)
    return float(np.dot(v1, v2) / denom) if denom > 0 else 0.0


# ── Performance normalisation ─────────────────────────────────────────────────

def _normalize(value: float, min_val: float, max_val: float) -> float:
    if max_val == min_val:
        return 0.0
    return max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))


def compute_perf_norm(script: dict, max_views: float) -> float:
    views       = float(script.get("views") or 0)
    engagement  = float(script.get("engagement_rate") or 0)
    perf_score  = float(script.get("performance_score") or 0)
    return (
        0.5 * _normalize(views, 0, max_views) +
        0.3 * _normalize(engagement, 0, 1.0) +
        0.2 * _normalize(perf_score, 0, 100)
    )


# ── Hybrid scoring ────────────────────────────────────────────────────────────

def score_and_rank(
    query_embedding: list[float],
    candidates: list[dict],
    top_k: int = 10,
) -> list[dict]:
    """
    Score candidates using hybrid formula and return top_k results.
    Each result dict includes: similarity_percent, semantic_score, hybrid_score.
    """
    if not candidates:
        return []

    max_views = max((float(s.get("views") or 0) for s in candidates), default=1.0) or 1.0
    alpha = settings.similarity_alpha
    beta  = settings.similarity_beta
    boost = settings.top_script_boost

    scored = []
    for script in candidates:
        emb = script.get("embedding")
        if not emb:
            continue

        sem_sim   = cosine_similarity(query_embedding, emb)
        perf_norm = compute_perf_norm(script, max_views)
        hybrid    = alpha * sem_sim + beta * perf_norm

        if script.get("is_top_script"):
            hybrid = min(hybrid * boost, 1.0)

        scored.append({
            **script,
            "semantic_score":      round(sem_sim, 4),
            "similarity":          round(sem_sim, 4),
            "similarity_percent":  round(sem_sim * 100, 1),
            "hybrid_score":        round(hybrid, 4),
        })

    scored.sort(key=lambda x: x["hybrid_score"], reverse=True)
    return scored[:top_k]


# ── RAG context builder ───────────────────────────────────────────────────────

def get_rag_context(query_embedding: list[float]) -> tuple[list[dict], bool]:
    """
    Retrieve and rank context scripts for AI suggestion generation.

    Rule: Use ONLY Top Scripts as RAG context.
    Fallback: If fewer than TOP_SCRIPT_MIN_COUNT top scripts have embeddings,
              supplement with best-scoring general scripts.

    Returns: (context_scripts, used_top_scripts_only)
    """
    min_count = settings.top_script_min_count
    ctx_count = settings.similarity_context_count

    # Primary: Top Scripts with embeddings
    top_scripts = db.get_top_scripts_with_embeddings()
    ranked_top  = score_and_rank(query_embedding, top_scripts, top_k=ctx_count)

    if len(ranked_top) >= min_count:
        return ranked_top[:ctx_count], True

    # Fallback: supplement from all scripts
    all_scripts  = db.get_scripts_with_embeddings()
    ranked_all   = score_and_rank(query_embedding, all_scripts, top_k=ctx_count)

    # Merge — top scripts first, fill remaining slots from general pool
    seen_ids = {s["id"] for s in ranked_top}
    extras   = [s for s in ranked_all if str(s["id"]) not in seen_ids]
    merged   = (ranked_top + extras)[:ctx_count]

    return merged, False


# ── Context document builder ──────────────────────────────────────────────────

def build_context_string(context_scripts: list[dict]) -> str:
    """Render context scripts as structured text for the LLM prompt."""
    parts = []
    for i, s in enumerate(context_scripts, 1):
        views       = f"{int(s.get('views', 0)):,}"
        engagement  = f"{float(s.get('engagement_rate', 0)) * 100:.1f}%"
        score       = s.get("performance_score", 0)
        top_badge   = " ⭐ Top Script" if s.get("is_top_script") else ""

        content = (s.get("content") or "")[:1500]   # context window pruning
        hook    = (s.get("hook") or "")

        parts.append(
            f"--- Reference {i}: {s.get('title', 'Untitled')}{top_badge} ---\n"
            f"Views: {views}  |  Engagement: {engagement}  |  Score: {score}/100\n"
            f"Hook: {hook}\n\n"
            f"{content}"
        )
    return "\n\n".join(parts)
