import os
import psycopg2
import numpy as np
import json
from psycopg2.extras import RealDictCursor
from typing import Optional
from uuid import UUID
from dotenv import load_dotenv

load_dotenv()


def parse_embedding(emb):
    """Parse embedding from database to list of floats"""
    if emb is None:
        return None
    if isinstance(emb, list):
        return [float(x) for x in emb]
    if isinstance(emb, str):
        return json.loads(emb)
    return list(emb)


class SupabaseService:
    def __init__(self):
        self.db_url = os.getenv("DATABASE_URL")
        self._conn = None

    @property
    def conn(self):
        if self._conn is None:
            self._conn = psycopg2.connect(self.db_url)
        return self._conn

    def get_all_scripts(self):
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, title, content, hook, category, performance_score, views, engagement_rate, created_at, updated_at FROM scripts ORDER BY created_at DESC"
            )
            return cur.fetchall()

    def get_script_by_id(self, script_id: str):
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, title, content, hook, category, performance_score, views, engagement_rate, created_at, updated_at FROM scripts WHERE id = %s",
                (script_id,),
            )
            return cur.fetchone()

    def create_script(self, data: dict):
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO scripts (title, content, hook, category, performance_score, views, engagement_rate)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)
                   RETURNING id, title, content, hook, category, performance_score, views, engagement_rate, created_at, updated_at""",
                (
                    data["title"],
                    data.get("content"),
                    data.get("hook"),
                    data["category"],
                    data["performance_score"],
                    data["views"],
                    data["engagement_rate"],
                ),
            )
            self.conn.commit()
            return cur.fetchone()

    def update_script(self, script_id: str, data: dict):
        fields = []
        values = []
        for key, value in data.items():
            if value is not None:
                fields.append(f"{key} = %s")
                values.append(value)
        
        if not fields:
            return self.get_script_by_id(script_id)
        
        values.append(script_id)
        
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"UPDATE scripts SET {', '.join(fields)}, updated_at = NOW() WHERE id = %s RETURNING id, title, content, hook, category, performance_score, views, engagement_rate, created_at, updated_at",
                values,
            )
            self.conn.commit()
            return cur.fetchone()

    def delete_script(self, script_id: str):
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM scripts WHERE id = %s", (script_id,))
            self.conn.commit()
            return cur.rowcount > 0

    def get_scripts_with_embeddings(self):
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, title, content, hook, category, performance_score, views, engagement_rate, embedding::text as embedding FROM scripts WHERE embedding IS NOT NULL"
            )
            rows = cur.fetchall()
            # Parse embeddings to lists
            for row in rows:
                if 'embedding' in row and row['embedding']:
                    row['embedding'] = parse_embedding(row['embedding'])
            return rows

    def close(self):
        self.conn.close()
