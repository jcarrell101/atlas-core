import os
import psycopg2
from fastapi import FastAPI
from datetime import datetime

app = FastAPI(title="Atlas Core API")

DB_HOST = os.getenv("DB_HOST", "postgres")
DB_NAME = os.getenv("DB_NAME", "jarvis")
DB_USER = os.getenv("DB_USER", "jarvis")
DB_PASSWORD = os.getenv("DB_PASSWORD", "ChangeThisPassword")

def db():
    return psycopg2.connect(host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD)

@app.get("/")
def root():
    return {"service": "Atlas Core API", "status": "online", "time": datetime.utcnow().isoformat()}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/stats")
def stats():
    conn = db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM files;")
    files = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM assets;")
    assets = cur.fetchone()[0]
    cur.close()
    conn.close()
    return {"files": files, "assets": assets}

@app.get("/recent-files")
def recent_files():
    conn = db()
    cur = conn.cursor()
    cur.execute("""
        SELECT file_name, category, size_bytes, indexed_at
        FROM files
        ORDER BY indexed_at DESC
        LIMIT 25;
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            "file_name": r[0],
            "category": r[1],
            "size_bytes": r[2],
            "indexed_at": r[3].isoformat() if r[3] else None
        }
        for r in rows
    ]
