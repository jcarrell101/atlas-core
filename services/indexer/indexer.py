import os, time, hashlib, json
from datetime import datetime
import psycopg2
import redis
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

WATCH_PATH = os.getenv("WATCH_PATH", "/watch")
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_NAME = os.getenv("DB_NAME", "jarvis")
DB_USER = os.getenv("DB_USER", "jarvis")
DB_PASSWORD = os.getenv("DB_PASSWORD", "ChangeThisPassword")
REDIS_HOST = os.getenv("REDIS_HOST", "redis")

SKIP_DIRS = {"$recycle.bin", "system volume information", ".git", "node_modules", "__pycache__"}

r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)

def db():
    return psycopg2.connect(host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD)

def sha256_file(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        return h.hexdigest()
    except Exception:
        return None

def category_guess(name, ext):
    n = name.lower()
    if ext in [".pdf", ".dwg", ".dxf"] and any(x in n for x in ["plan","sheet","drawing","permit","blueprint","rev"]):
        return "engineering_plans"
    if ext in [".ai",".eps",".svg",".cdr",".psd"]:
        return "artwork"
    if ext in [".jpg",".jpeg",".png",".heic",".webp",".tif",".tiff"]:
        return "image"
    if ext in [".stl",".3mf",".dxf"]:
        return "cnc_laser_3d"
    if ext in [".doc",".docx",".xls",".xlsx",".ppt",".pptx",".txt",".csv"]:
        return "document"
    if ext in [".zip",".7z",".rar"]:
        return "archive"
    return "unknown"

def should_skip(path):
    p = path.lower()
    return any(x in p for x in SKIP_DIRS)

def upsert_file(path):
    if should_skip(path) or not os.path.isfile(path):
        return

    st = os.stat(path)
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    size = st.st_size
    modified = datetime.fromtimestamp(st.st_mtime)
    file_hash = sha256_file(path)
    category = category_guess(name, ext)

    conn = db()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO files (full_path,file_name,extension,size_bytes,modified_at,sha256,category,indexed_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,NOW())
        ON CONFLICT (full_path)
        DO UPDATE SET file_name=EXCLUDED.file_name,
                      extension=EXCLUDED.extension,
                      size_bytes=EXCLUDED.size_bytes,
                      modified_at=EXCLUDED.modified_at,
                      sha256=EXCLUDED.sha256,
                      category=EXCLUDED.category,
                      indexed_at=NOW()
        RETURNING id;
    """, (path, name, ext, size, modified, file_hash, category))

    file_id = cur.fetchone()[0]

    cur.execute("""
        INSERT INTO assets (asset_type,name,description,source,updated_at)
        VALUES ('file',%s,%s,'indexer',NOW())
        RETURNING id;
    """, (name, path))

    asset_id = cur.fetchone()[0]

    cur.execute("""
        INSERT INTO file_assets (file_id, asset_id)
        VALUES (%s,%s)
        ON CONFLICT DO NOTHING;
    """, (file_id, asset_id))

    conn.commit()
    cur.close()
    conn.close()

    r.lpush("atlas:events", json.dumps({
        "event": "file_indexed",
        "path": path,
        "file_name": name,
        "category": category,
        "sha256": file_hash
    }))

    print(f"Indexed: {path}", flush=True)

def scan_existing():
    print(f"Initial scan: {WATCH_PATH}", flush=True)
    for root, dirs, files in os.walk(WATCH_PATH):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS]
        for f in files:
            upsert_file(os.path.join(root, f))
    print("Initial scan complete.", flush=True)

class Handler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            time.sleep(1)
            upsert_file(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            time.sleep(1)
            upsert_file(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            time.sleep(1)
            upsert_file(event.dest_path)

if __name__ == "__main__":
    scan_existing()
    handler = Handler()
    observer = Observer()
    observer.schedule(handler, WATCH_PATH, recursive=True)
    observer.start()
    print(f"Watching: {WATCH_PATH}", flush=True)

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
