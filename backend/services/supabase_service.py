"""
Database service for scripts table.
Uses the shared connection pool from core.database.
"""
import json
from typing import Optional
from core.database import get_cursor


def _parse_embedding(emb) -> Optional[list[float]]:
    """Parse pgvector embedding to list[float]."""
    if emb is None:
        return None
    if isinstance(emb, list):
        return [float(x) for x in emb]
    if isinstance(emb, str):
        # pgvector returns '[x,y,z,...]' format
        return [float(x) for x in emb.strip("[]").split(",")]
    return list(emb)


_SCRIPT_COLS = """
    id, title, content, hook, category,
    performance_score, views, engagement_rate,
    is_top_script, hybrid_score, promoted_at, source,
    created_at, updated_at
"""


class SupabaseService:
    """Compatibility wrapper — all methods use the shared DB pool."""

    def get_all_scripts(self, is_top_script: Optional[bool] = None):
        with get_cursor(commit=False) as cur:
            if is_top_script is not None:
                cur.execute(
                    f"SELECT {_SCRIPT_COLS} FROM scripts WHERE is_top_script = %s ORDER BY hybrid_score DESC, created_at DESC",
                    (is_top_script,),
                )
            else:
                cur.execute(
                    f"SELECT {_SCRIPT_COLS} FROM scripts ORDER BY created_at DESC"
                )
            return [dict(r) for r in cur.fetchall()]

    def get_script_by_id(self, script_id: str) -> Optional[dict]:
        with get_cursor(commit=False) as cur:
            cur.execute(
                f"SELECT {_SCRIPT_COLS} FROM scripts WHERE id = %s",
                (script_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def create_script(self, data: dict) -> dict:
        with get_cursor() as cur:
            cur.execute(
                """
                INSERT INTO scripts
                    (title, content, hook, category, performance_score,
                     views, engagement_rate, source, is_top_script)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, title, content, hook, category,
                    performance_score, views, engagement_rate,
                    is_top_script, hybrid_score, promoted_at, source,
                    created_at, updated_at
                """,
                (
                    data.get("title", "Untitled"),
                    data.get("content"),
                    data.get("hook"),
                    data.get("category", "Other"),
                    data.get("performance_score", 50),
                    data.get("views", 0),
                    data.get("engagement_rate", 0.03),
                    data.get("source", "manual"),
                    data.get("is_top_script", False),
                ),
            )
            return dict(cur.fetchone())

    def update_script(self, script_id: str, data: dict) -> Optional[dict]:
        allowed = {
            "title", "content", "hook", "category", "performance_score",
            "views", "engagement_rate", "is_top_script", "hybrid_score",
            "promoted_at", "source",
        }
        updates = {k: v for k, v in data.items() if k in allowed and v is not None}
        if not updates:
            return self.get_script_by_id(script_id)

        fields = ", ".join(f"{k} = %s" for k in updates)
        values = list(updates.values()) + [script_id]

        with get_cursor() as cur:
            cur.execute(
                f"""
                UPDATE scripts
                SET {fields}, updated_at = NOW()
                WHERE id = %s
                RETURNING {_SCRIPT_COLS}
                """,
                values,
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def update_script_embedding(self, script_id: str, embedding: list[float]) -> bool:
        """Store embedding vector and recalculate hybrid_score."""
        with get_cursor() as cur:
            cur.execute(
                "UPDATE scripts SET embedding = %s::vector WHERE id = %s",
                (str(embedding), script_id),
            )
            return cur.rowcount > 0

    def promote_script(self, script_id: str, is_top: bool) -> Optional[dict]:
        """Promote or demote a script as a Top Script."""
        with get_cursor() as cur:
            cur.execute(
                """
                UPDATE scripts
                SET is_top_script = %s,
                    promoted_at   = CASE WHEN %s THEN NOW() ELSE NULL END,
                    updated_at    = NOW()
                WHERE id = %s
                RETURNING id, is_top_script, hybrid_score, promoted_at
                """,
                (is_top, is_top, script_id),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def delete_script(self, script_id: str) -> bool:
        with get_cursor() as cur:
            cur.execute("DELETE FROM scripts WHERE id = %s", (script_id,))
            return cur.rowcount > 0

    def match_scripts(self, query_embedding: list[float], match_count: int = 50):
        """Call the match_scripts() stored procedure for fast ANN search via pgvector."""
        with get_cursor(commit=False) as cur:
            cur.execute(
                "SELECT * FROM match_scripts(%s::vector, %s)",
                (str(query_embedding), match_count),
            )
            return [dict(r) for r in cur.fetchall()]

    def get_scripts_with_embeddings(self):
        """Return scripts that have embeddings — used by the analyze pipeline."""
        with get_cursor(commit=False) as cur:
            cur.execute(
                f"""
                SELECT {_SCRIPT_COLS},
                       embedding::text AS embedding
                FROM scripts
                WHERE embedding IS NOT NULL
                """
            )
            rows = cur.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["embedding"] = _parse_embedding(d.get("embedding"))
            result.append(d)
        return result

    def get_top_scripts_with_embeddings(self):
        """Return ONLY Top Scripts with embeddings — used as RAG context."""
        with get_cursor(commit=False) as cur:
            cur.execute(
                """
                SELECT id, title, content, hook, category,
                       performance_score, views, engagement_rate,
                       is_top_script, hybrid_score,
                       embedding::text AS embedding
                FROM scripts
                WHERE embedding IS NOT NULL AND is_top_script = true
                ORDER BY hybrid_score DESC
                """
            )
            rows = cur.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["embedding"] = _parse_embedding(d.get("embedding"))
            result.append(d)
        return result

    # ── Phase 9: Rewritten Scripts & Suggestions Persistence ──────────────────

    def create_rewritten_script(self, data: dict, suggestions: Optional[dict] = None) -> dict:
        """
        Save a rewritten script and its strategic suggestions in a single transaction.
        """
        with get_cursor() as cur:
            # 1. Insert into rewritten_scripts
            cur.execute(
                """
                INSERT INTO rewritten_scripts
                    (parent_script_id, title, content, rewrite_mode, platform)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, parent_script_id, title, content, rewrite_mode, platform, created_at
                """,
                (
                    data.get("script_id"),
                    data.get("title", "Untitled [Optimized]"),
                    data.get("content"),
                    data.get("rewrite_mode", "full"),
                    data.get("platform"),
                ),
            )
            rewrite = dict(cur.fetchone())

            # 2. Insert suggestions if provided
            if suggestions:
                cur.execute(
                    """
                    INSERT INTO strategic_suggestions_history
                        (rewrite_id, audit_report, transcreation)
                    VALUES (%s, %s, %s)
                    """,
                    (
                        rewrite["id"],
                        json.dumps(suggestions.get("audit_report", {})),
                        json.dumps(suggestions.get("transcreation", {})),
                    ),
                )
            
            return rewrite

    def get_all_rewritten_scripts(self) -> list[dict]:
        with get_cursor(commit=False) as cur:
            cur.execute(
                """
                SELECT id, parent_script_id, title, content, rewrite_mode, platform, created_at
                FROM rewritten_scripts
                ORDER BY created_at DESC
                """
            )
            return [dict(r) for r in cur.fetchall()]

    def get_suggestions_for_rewrite(self, rewrite_id: str) -> Optional[dict]:
        with get_cursor(commit=False) as cur:
            cur.execute(
                """
                SELECT id, rewrite_id, audit_report, transcreation, created_at
                FROM strategic_suggestions_history
                WHERE rewrite_id = %s
                """,
                (rewrite_id,),
            )
            row = cur.fetchone()
            if row:
                d = dict(row)
                # Parse JSON strings if they were returned as strings (depends on driver)
                if isinstance(d["audit_report"], str):
                    d["audit_report"] = json.loads(d["audit_report"])
                if isinstance(d["transcreation"], str):
                    d["transcreation"] = json.loads(d["transcreation"])
                return d
            return None
