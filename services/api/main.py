import os
import psycopg2
from fastapi import FastAPI
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Atlas Core API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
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
@app.get("/search")
def search(q: str = ""):
    if not q.strip():
        return []

    conn = db()
    cur = conn.cursor()

    cur.execute("""
        SELECT file_name, full_path, category, size_bytes, indexed_at
        FROM files
        WHERE
            file_name ILIKE %s
            OR full_path ILIKE %s
            OR category ILIKE %s
        ORDER BY indexed_at DESC
        LIMIT 50;
    """, (f"%{q}%", f"%{q}%", f"%{q}%"))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    return [
        {
            "file_name": r[0],
            "full_path": r[1],
            "category": r[2],
            "size_bytes": r[3],
            "indexed_at": r[4].isoformat() if r[4] else None
        }
        for r in rows
    ]

@app.get("/duplicates")
def duplicates():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        SELECT sha256, COUNT(*) AS copies, SUM(size_bytes) AS total_size
        FROM files
        WHERE sha256 IS NOT NULL
        GROUP BY sha256
        HAVING COUNT(*) > 1
        ORDER BY copies DESC, total_size DESC
        LIMIT 50;
    """)

    rows = cur.fetchall()
    cur.close()
    conn.close()

    return [
        {
            "sha256": r[0],
            "copies": r[1],
            "total_size": r[2]
        }
        for r in rows
    ]


@app.get("/duplicates/{sha256}")
def duplicate_files(sha256: str):
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        SELECT file_name, full_path, category, size_bytes, indexed_at
        FROM files
        WHERE sha256 = %s
        ORDER BY full_path;
    """, (sha256,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    return [
        {
            "file_name": r[0],
            "full_path": r[1],
            "category": r[2],
            "size_bytes": r[3],
            "indexed_at": r[4].isoformat() if r[4] else None
        }
        for r in rows
    ]