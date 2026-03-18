"""
Ingestion Job Service — CRUD operations for ingestion_jobs table.
Tracks the lifecycle of each YouTube URL ingestion request.
"""
import json
from typing import Optional
from core.database import get_cursor


def create_job(url: str) -> dict:
    """Create a new ingestion job record. Returns the created job."""
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO ingestion_jobs (url, status, progress)
            VALUES (%s, 'queued', 0)
            RETURNING id, url, status, source, progress, error_msg,
                      video_meta, script_id, created_at, updated_at
            """,
            (url,),
        )
        return dict(cur.fetchone())


def get_job(job_id: str) -> Optional[dict]:
    """Fetch a single job by ID."""
    with get_cursor(commit=False) as cur:
        cur.execute(
            """
            SELECT id, url, status, source, progress, error_msg,
                   video_meta, script_id, created_at, updated_at
            FROM ingestion_jobs
            WHERE id = %s
            """,
            (job_id,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def list_jobs(status: Optional[str] = None, limit: int = 50, offset: int = 0) -> tuple[list, int]:
    """List jobs with optional status filter. Returns (jobs, total_count)."""
    with get_cursor(commit=False) as cur:
        if status:
            cur.execute(
                """
                SELECT id, url, status, source, progress, error_msg,
                       video_meta, script_id, created_at, updated_at
                FROM ingestion_jobs
                WHERE status = %s
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
                """,
                (status, limit, offset),
            )
            rows = cur.fetchall()
            cur.execute("SELECT COUNT(*) as cnt FROM ingestion_jobs WHERE status = %s", (status,))
        else:
            cur.execute(
                """
                SELECT id, url, status, source, progress, error_msg,
                       video_meta, script_id, created_at, updated_at
                FROM ingestion_jobs
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
                """,
                (limit, offset),
            )
            rows = cur.fetchall()
            cur.execute("SELECT COUNT(*) as cnt FROM ingestion_jobs")

        total = cur.fetchone()["cnt"]
        return [dict(r) for r in rows], total


def update_job(job_id: str, **kwargs) -> Optional[dict]:
    """
    Update specific fields on a job.
    Accepted kwargs: status, source, progress, error_msg, video_meta, script_id
    """
    allowed = {"status", "source", "progress", "error_msg", "video_meta", "script_id"}
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if not updates:
        return get_job(job_id)

    # Serialize JSONB fields
    if "video_meta" in updates and isinstance(updates["video_meta"], dict):
        updates["video_meta"] = json.dumps(updates["video_meta"])

    fields = ", ".join(f"{k} = %s" for k in updates.keys())
    values = list(updates.values()) + [job_id]

    with get_cursor() as cur:
        cur.execute(
            f"""
            UPDATE ingestion_jobs
            SET {fields}, updated_at = NOW()
            WHERE id = %s
            RETURNING id, url, status, source, progress, error_msg,
                      video_meta, script_id, created_at, updated_at
            """,
            values,
        )
        row = cur.fetchone()
        return dict(row) if row else None


def delete_job(job_id: str) -> bool:
    """Delete an ingestion job. Returns True if deleted."""
    with get_cursor() as cur:
        cur.execute("DELETE FROM ingestion_jobs WHERE id = %s", (job_id,))
        return cur.rowcount > 0


def fail_stale_jobs() -> int:
    """Mark all queued/processing jobs as failed (call on startup)."""
    with get_cursor() as cur:
        cur.execute(
            """
            UPDATE ingestion_jobs
            SET status = 'failed',
                error_msg = 'Aborted: System restart or shutdown while processing',
                updated_at = NOW()
            WHERE status IN ('queued', 'processing')
            """
        )
        return cur.rowcount
