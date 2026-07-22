"""
Universal Document Ingestion & RAG service.

Supported formats: PDF, DOCX, XLSX/XLS, TXT, CSV, PNG/JPG/TIFF images.
"""
from __future__ import annotations

import io
import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain.schema import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..core.config import get_settings
from ..core.vector_db import upsert_documents

logger = logging.getLogger(__name__)

# ── In-memory document registry ─────────────────────────────────────────────
# { doc_id: { id, name, type, size, page_count, status, ingested_at, chunks } }
_registry: dict[str, dict] = {}


def get_all_documents() -> list[dict]:
    return list(_registry.values())


def get_document(doc_id: str) -> dict | None:
    return _registry.get(doc_id)


# ── Loader helpers ───────────────────────────────────────────────────────────

def _load_pdf(data: bytes) -> list[str]:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text)
    return pages


def _load_docx(data: bytes) -> list[str]:
    import docx
    doc = docx.Document(io.BytesIO(data))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    # Also extract tables
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                paragraphs.append(row_text)
    return paragraphs


def _load_xlsx(data: bytes, filename: str) -> list[str]:
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    sheets = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = []
        for row in ws.iter_rows(values_only=True):
            cells = [str(c) for c in row if c is not None]
            if cells:
                rows.append(" | ".join(cells))
        if rows:
            sheets.append(f"[Sheet: {sheet_name}]\n" + "\n".join(rows))
    return sheets


def _load_csv(data: bytes) -> list[str]:
    import csv
    text = data.decode("utf-8", errors="replace")
    reader = csv.reader(io.StringIO(text))
    rows = [" | ".join(r) for r in reader if any(r)]
    # Chunk every 100 rows
    chunks = []
    for i in range(0, len(rows), 100):
        chunks.append("\n".join(rows[i : i + 100]))
    return chunks


def _load_text(data: bytes) -> list[str]:
    text = data.decode("utf-8", errors="replace")
    return [text]


def _load_image(data: bytes, filename: str) -> list[str]:
    """Return a best-effort text description via pytesseract OCR (if available)."""
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(io.BytesIO(data))
        text = pytesseract.image_to_string(img)
        if text.strip():
            return [f"[OCR from image: {filename}]\n{text}"]
    except Exception:
        pass
    return [f"[Image file: {filename}] — OCR not available on this instance."]


# ── Main ingest function ─────────────────────────────────────────────────────

def ingest_document(
    filename: str,
    data: bytes,
    doc_type: str = "auto",
) -> dict:
    """
    Parse, chunk, embed, and store a document.
    Returns the registry entry.
    """
    doc_id = str(uuid.uuid4())
    cfg = get_settings()
    ext = Path(filename).suffix.lower()

    # Detect type
    if doc_type == "auto":
        if ext == ".pdf":
            doc_type = "pdf"
        elif ext in (".docx", ".doc"):
            doc_type = "docx"
        elif ext in (".xlsx", ".xls"):
            doc_type = "xlsx"
        elif ext == ".csv":
            doc_type = "csv"
        elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".tif"):
            doc_type = "image"
        else:
            doc_type = "text"

    # Record initial state
    entry: dict[str, Any] = {
        "id": doc_id,
        "name": filename,
        "type": doc_type,
        "size": len(data),
        "page_count": 0,
        "status": "processing",
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "chunks": 0,
        "error": None,
    }
    _registry[doc_id] = entry

    try:
        # ── Load raw text pages ──────────────────────────────────────────────
        if doc_type == "pdf":
            pages = _load_pdf(data)
        elif doc_type == "docx":
            pages = _load_docx(data)
        elif doc_type == "xlsx":
            pages = _load_xlsx(data, filename)
        elif doc_type == "csv":
            pages = _load_csv(data)
        elif doc_type == "image":
            pages = _load_image(data, filename)
        else:
            pages = _load_text(data)

        entry["page_count"] = len(pages)

        if not pages:
            raise ValueError("No extractable text found in document.")

        # ── Split into chunks ────────────────────────────────────────────────
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=cfg.CHUNK_SIZE,
            chunk_overlap=cfg.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ".", " ", ""],
        )
        docs: list[Document] = []
        for page_idx, page_text in enumerate(pages):
            for chunk in splitter.split_text(page_text):
                docs.append(
                    Document(
                        page_content=chunk,
                        metadata={
                            "doc_id": doc_id,
                            "source": filename,
                            "doc_type": doc_type,
                            "page": page_idx + 1,
                        },
                    )
                )

        if not docs:
            raise ValueError("Text splitting produced no chunks.")

        # ── Embed + store ────────────────────────────────────────────────────
        upsert_documents(docs)

        entry["chunks"] = len(docs)
        entry["status"] = "ready"

    except Exception as exc:
        logger.exception("Ingestion failed for %s", filename)
        entry["status"] = "error"
        entry["error"] = str(exc)

    return entry
