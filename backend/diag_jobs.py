from core.database import get_cursor
import json

def check_jobs():
    with get_cursor(commit=False) as cur:
        cur.execute("SELECT id, url, status, progress, updated_at FROM ingestion_jobs WHERE status IN ('queued', 'processing')")
        jobs = cur.fetchall()
        print(json.dumps([dict(j) for j in jobs], indent=2, default=str))

if __name__ == "__main__":
    try:
        check_jobs()
    except Exception as e:
        print(f"Error: {e}")
