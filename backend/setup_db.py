import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

cur.execute("""
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS scripts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    content TEXT,
    hook TEXT,
    category TEXT DEFAULT 'Other',
    performance_score INTEGER DEFAULT 50,
    views BIGINT DEFAULT 0,
    engagement_rate FLOAT DEFAULT 0.05,
    embedding VECTOR(768),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_scripts_category ON scripts(category);
CREATE INDEX IF NOT EXISTS idx_scripts_performance ON scripts(performance_score DESC);
CREATE INDEX IF NOT EXISTS idx_scripts_created ON scripts(created_at DESC);
""")

conn.commit()
print("Database tables created successfully!")
cur.close()
conn.close()
