"""
Phase 1 Database Migration
Adds new columns to the scripts table and creates the ingestion_jobs table.
Run once: python migrate_phase1.py
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

print("Running Phase 1 migration...")

# ── 1. Extend scripts table ──────────────────────────────────────────────────
cur.execute("""
ALTER TABLE scripts
    ADD COLUMN IF NOT EXISTS is_top_script  BOOLEAN      DEFAULT false,
    ADD COLUMN IF NOT EXISTS hybrid_score   FLOAT        DEFAULT 0.0,
    ADD COLUMN IF NOT EXISTS promoted_at    TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS source         TEXT         DEFAULT 'manual';
""")
print("  ✓ scripts table: added is_top_script, hybrid_score, promoted_at, source")

# ── 2. HNSW index on embedding column (fast ANN search) ─────────────────────
cur.execute("""
CREATE INDEX IF NOT EXISTS idx_scripts_embedding_hnsw
    ON scripts USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
""")
print("  ✓ HNSW index created on scripts.embedding")

# ── 3. Index for Top Scripts queries ────────────────────────────────────────
cur.execute("""
CREATE INDEX IF NOT EXISTS idx_scripts_top
    ON scripts (is_top_script, hybrid_score DESC)
    WHERE is_top_script = true;
""")
print("  ✓ Partial index created for top scripts")

# ── 4. Create ingestion_jobs table ───────────────────────────────────────────
cur.execute("""
CREATE TABLE IF NOT EXISTS ingestion_jobs (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    url         TEXT        NOT NULL,
    status      TEXT        NOT NULL DEFAULT 'queued',
    source      TEXT,
    progress    INTEGER     NOT NULL DEFAULT 0,
    error_msg   TEXT,
    video_meta  JSONB,
    script_id   UUID        REFERENCES scripts(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
""")
print("  ✓ ingestion_jobs table created")

# ── 5. Index ingestion_jobs for status polling ───────────────────────────────
cur.execute("""
CREATE INDEX IF NOT EXISTS idx_ingestion_jobs_status
    ON ingestion_jobs (status, created_at DESC);
""")
print("  ✓ Index on ingestion_jobs.status created")

# ── 6. match_scripts stored procedure (pgvector ANN + cosine similarity) ─────
cur.execute("""
CREATE OR REPLACE FUNCTION match_scripts(
    query_embedding vector(768),
    match_count     int DEFAULT 50
)
RETURNS TABLE (
    id               uuid,
    title            text,
    content          text,
    hook             text,
    category         text,
    is_top_script    boolean,
    hybrid_score     float,
    views            bigint,
    engagement_rate  float,
    performance_score int,
    source           text,
    similarity       float
)
LANGUAGE sql STABLE AS $$
    SELECT
        id,
        title,
        content,
        hook,
        category,
        is_top_script,
        hybrid_score,
        views,
        engagement_rate,
        performance_score,
        source,
        1 - (embedding <=> query_embedding) AS similarity
    FROM scripts
    WHERE embedding IS NOT NULL
    ORDER BY embedding <=> query_embedding
    LIMIT match_count;
$$;
""")
print("  ✓ match_scripts() stored procedure created")

conn.commit()
cur.close()
conn.close()

print("\n✅ Phase 1 migration complete!")
