import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

print("Updating match_scripts stored procedure (including embedding)...")
cur.execute("""
DROP FUNCTION IF EXISTS match_scripts(vector, int);

CREATE OR REPLACE FUNCTION match_scripts(query_embedding vector(768), match_count int)
RETURNS TABLE (
    id uuid,
    title text,
    content text,
    hook text,
    category text,
    performance_score int,
    views bigint,
    engagement_rate float,
    is_top_script boolean,
    similarity float,
    embedding vector(768)
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        s.id,
        s.title,
        s.content,
        s.hook,
        s.category,
        s.performance_score,
        s.views,
        s.engagement_rate,
        s.is_top_script,
        1 - (s.embedding <=> query_embedding) AS similarity,
        s.embedding
    FROM scripts s
    ORDER BY similarity DESC
    LIMIT match_count;
END;
$$;
""")

conn.commit()
print("Migration successful! match_scripts procedure updated with embedding.")
cur.close()
conn.close()
