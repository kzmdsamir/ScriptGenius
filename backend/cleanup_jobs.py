from core.database import get_cursor

def cleanup():
    print("Starting cleanup of stuck ingestion jobs...")
    with get_cursor(commit=True) as cur:
        cur.execute("""
            UPDATE ingestion_jobs 
            SET status = 'failed', 
                error_msg = 'Stale job cleared during reliability update',
                updated_at = NOW()
            WHERE status IN ('queued', 'processing')
        """)
        rowcount = cur.rowcount
        print(f"Cleanup complete. {rowcount} jobs marked as failed.")

if __name__ == "__main__":
    try:
        cleanup()
    except Exception as e:
        print(f"Cleanup failed: {e}")
