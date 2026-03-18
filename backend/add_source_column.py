import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

try:
    conn = psycopg2.connect(os.getenv("DATABASE_URL"))
    cur = conn.cursor()

    print("Adding 'source' column to scripts table...")
    cur.execute("ALTER TABLE scripts ADD COLUMN IF NOT EXISTS source TEXT DEFAULT 'manual';")
    
    conn.commit()
    print("Database updated successfully.")
    cur.close()
    conn.close()
except Exception as e:
    print(f"Error updating database: {e}")
