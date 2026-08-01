import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from app.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'processing',
    fields_json TEXT,
    field_count INTEGER DEFAULT 0,
    ocr_ms INTEGER,
    llm_ms INTEGER,
    total_ms INTEGER,
    error TEXT,
    created_at TEXT NOT NULL
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute(SCHEMA)


def create_document(filename: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO documents (filename, status, created_at) VALUES (?, ?, ?)",
            (filename, "processing", datetime.now(timezone.utc).isoformat()),
        )
        return cur.lastrowid


def complete_document(doc_id: int, fields: dict, ocr_ms: int, llm_ms: int, total_ms: int):
    with get_conn() as conn:
        conn.execute(
            """UPDATE documents
               SET status = 'done', fields_json = ?, field_count = ?,
                   ocr_ms = ?, llm_ms = ?, total_ms = ?
               WHERE id = ?""",
            (json.dumps(fields, ensure_ascii=False), len(fields), ocr_ms, llm_ms, total_ms, doc_id),
        )


def fail_document(doc_id: int, error: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE documents SET status = 'error', error = ? WHERE id = ?",
            (error, doc_id),
        )


def update_fields(doc_id: int, fields: dict):
    with get_conn() as conn:
        conn.execute(
            "UPDATE documents SET fields_json = ?, field_count = ? WHERE id = ?",
            (json.dumps(fields, ensure_ascii=False), len(fields), doc_id),
        )


def get_document(doc_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return dict(row) if row else None


def list_documents(limit: int = 50):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_stats():
    with get_conn() as conn:
        row = conn.execute(
            """SELECT
                 COUNT(*) AS total,
                 SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) AS done,
                 SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) AS errors,
                 AVG(CASE WHEN status = 'done' THEN total_ms END) AS avg_ms,
                 AVG(CASE WHEN status = 'done' THEN field_count END) AS avg_fields
               FROM documents"""
        ).fetchone()
        total = row["total"] or 0
        done = row["done"] or 0
        return {
            "total": total,
            "done": done,
            "errors": row["errors"] or 0,
            "avg_ms": round(row["avg_ms"]) if row["avg_ms"] else 0,
            "avg_fields": round(row["avg_fields"], 1) if row["avg_fields"] else 0,
            "success_rate": round(done / total * 100, 1) if total else 0,
        }
