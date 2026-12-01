import sqlite3, re
from pathlib import Path
DB = Path(__file__).resolve().parent.parent / "data" / "knowledge.sqlite3"
DOCS = Path(__file__).resolve().parent.parent / "data" / "knowledge"

def conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, source TEXT, body TEXT)")
    c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(source, body, content='chunks', content_rowid='id')")
    return c

def ingest_text(source, text):
    text = re.sub(r'\s+', ' ', text).strip()
    pieces = [text[i:i+1100] for i in range(0, len(text), 900)] or []
    c = conn()
    for p in pieces:
        cur = c.execute("INSERT INTO chunks(source,body) VALUES(?,?)", (source, p))
        c.execute("INSERT INTO chunks_fts(rowid,source,body) VALUES(?,?,?)", (cur.lastrowid, source, p))
    c.commit(); c.close()
    return len(pieces)

def ingest_file(path):
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
            text = "\n".join(page.extract_text() or "" for page in PdfReader(str(p)).pages)
        except Exception as e:
            raise ValueError(f"PDF extraction failed: {e}")
    else:
        text = p.read_text(encoding="utf-8", errors="ignore")
    return ingest_text(p.name, text)

def search(query, limit=6):
    c = conn()
    try:
        rows = c.execute("SELECT source,body FROM chunks_fts WHERE chunks_fts MATCH ? LIMIT ?", (query, limit)).fetchall()
    except sqlite3.OperationalError:
        words = [w for w in query.split() if w]
        if not words:
            c.close(); return []
        rows = c.execute("SELECT source,body FROM chunks WHERE " + " OR ".join("body LIKE ?" for _ in words) + " LIMIT ?", tuple(f"%{w}%" for w in words) + (limit,)).fetchall()
    c.close()
    return [{"source": s, "text": b} for s, b in rows]
