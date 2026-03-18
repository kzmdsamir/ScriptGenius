import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

try:
    conn = psycopg2.connect(os.getenv("DATABASE_URL"))
    cur = conn.cursor()

    print("Fixing embedding dimension mismatch...")
    # Drop existing column and recreate with correct dimension (768)
    cur.execute("ALTER TABLE scripts DROP COLUMN IF EXISTS embedding;")
    cur.execute("ALTER TABLE scripts ADD COLUMN embedding VECTOR(768);")
    
    conn.commit()
    print("Database dimension fix applied successfully (768).")
    cur.close()
    conn.close()
except Exception as e:
    print(f"Error fixing database: {e}")
