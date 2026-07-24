"""
SQLite-backed document registry.
Replaces the in-memory dict so documents survive server restarts.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any

from .config import get_settings

_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    cfg = get_settings()
    Path(cfg.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(cfg.DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with _lock, _conn() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                type        TEXT NOT NULL,
                size        INTEGER NOT NULL,
                page_count  INTEGER NOT NULL DEFAULT 0,
                chunks      INTEGER NOT NULL DEFAULT 0,
                status      TEXT NOT NULL DEFAULT 'processing',
                ingested_at TEXT NOT NULL,
                file_path   TEXT,
                error       TEXT,
                detections  TEXT
            )
        """)
        # For existing databases, try to add the column if it doesn't exist
        try:
            con.execute("ALTER TABLE documents ADD COLUMN detections TEXT")
        except sqlite3.OperationalError:
            pass # Column already exists
        con.commit()


def upsert_doc(doc: dict) -> None:
    with _lock, _conn() as con:
        con.execute("""
            INSERT INTO documents (id, name, type, size, page_count, chunks,
                                   status, ingested_at, file_path, error, detections)
            VALUES (:id, :name, :type, :size, :page_count, :chunks,
                    :status, :ingested_at, :file_path, :error, :detections)
            ON CONFLICT(id) DO UPDATE SET
                page_count  = excluded.page_count,
                chunks      = excluded.chunks,
                status      = excluded.status,
                file_path   = excluded.file_path,
                error       = excluded.error,
                detections  = excluded.detections
        """, {
            "id":          doc["id"],
            "name":        doc["name"],
            "type":        doc["type"],
            "size":        doc["size"],
            "page_count":  doc.get("page_count", 0),
            "chunks":      doc.get("chunks", 0),
            "status":      doc.get("status", "processing"),
            "ingested_at": doc["ingested_at"],
            "file_path":   doc.get("file_path"),
            "error":       doc.get("error"),
            "detections":  doc.get("detections"),
        })
        con.commit()


def get_doc(doc_id: str) -> dict | None:
    with _lock, _conn() as con:
        row = con.execute(
            "SELECT * FROM documents WHERE id = ?", (doc_id,)
        ).fetchone()
    return dict(row) if row else None


def list_docs() -> list[dict]:
    with _lock, _conn() as con:
        rows = con.execute(
            "SELECT * FROM documents ORDER BY ingested_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def delete_doc(doc_id: str) -> None:
    with _lock, _conn() as con:
        con.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        con.commit()
