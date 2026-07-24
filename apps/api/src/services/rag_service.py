"""
Universal Document Ingestion & RAG service.
Persists files to disk, tracks registry in SQLite.
Supported: PDF, DOCX, XLSX/XLS, TXT, CSV, PNG/JPG/TIFF images.
"""
from __future__ import annotations

import io
import logging
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..core.config import get_settings
from ..core.database import delete_doc, get_doc, list_docs, upsert_doc
from ..core.vector_db import delete_document_chunks, upsert_documents

logger = logging.getLogger(__name__)


# ── Public registry accessors ─────────────────────────────────────────────────

def get_all_documents() -> list[dict]:
    return list_docs()


def get_document(doc_id: str) -> dict | None:
    return get_doc(doc_id)


# ── Loader helpers ────────────────────────────────────────────────────────────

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
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(
                cell.text.strip() for cell in row.cells if cell.text.strip()
            )
            if row_text:
                paragraphs.append(row_text)
    return paragraphs


def _load_xlsx(data: bytes) -> list[str]:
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
    chunks = []
    for i in range(0, len(rows), 100):
        chunks.append("\n".join(rows[i: i + 100]))
    return chunks


def _load_text(data: bytes) -> list[str]:
    return [data.decode("utf-8", errors="replace")]


def _load_image(data: bytes, filename: str) -> list[str]:
    from .ingest.pid_parser import PIDParser
    parser = PIDParser()
    if not parser.can_handle(filename):
        return [f"[Image file: {filename}] — Format not supported by PIDParser."]
    
    result = parser.parse(data, filename)
    
    content = f"Filename: {filename}\n"
    content += f"Type: {result.metadata.get('doc_type', 'image')}\n\n"
    
    if result.raw_text and result.raw_text.strip():
        content += f"Raw Text:\n{result.raw_text}\n\n"
        
    if result.entities:
        content += "Entities:\n"
        for ent in result.entities:
            content += f"- {ent['label']} ({ent['entity_type']}): {ent.get('properties', {})}\n"
        content += "\n"
        
    if result.relationships:
        content += "Relationships:\n"
        for rel in result.relationships:
            content += f"- {rel['source_id']} is {rel.get('relationship_type', 'connected_to')} {rel['target_id']}\n"
        content += "\n"
        
    if not result.raw_text.strip() and not result.entities and not result.relationships:
        # Fallback to simple pytesseract if PID parser yields nothing
        try:
            import pytesseract
            from PIL import Image
            img = Image.open(io.BytesIO(data))
            text = pytesseract.image_to_string(img)
            if text.strip():
                return [f"[OCR from image: {filename}]\n{text}"]
        except Exception:
            pass
        return [f"[Image file: {filename}] — No extractable data found."]
        
    return [content]


# ── Main ingest ───────────────────────────────────────────────────────────────

def ingest_document(filename: str, data: bytes, doc_type: str = "auto") -> dict:
    """Parse, persist to disk, chunk, embed, and store a document."""
    doc_id = str(uuid.uuid4())
    cfg = get_settings()
    ext = Path(filename).suffix.lower()

    if doc_type == "auto":
        if ext == ".pdf":                                       doc_type = "pdf"
        elif ext in (".docx", ".doc"):                         doc_type = "docx"
        elif ext in (".xlsx", ".xls"):                         doc_type = "xlsx"
        elif ext == ".csv":                                     doc_type = "csv"
        elif ext in (".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".tif"):
            doc_type = "image"
        else:                                                   doc_type = "text"

    # ── Persist raw file to disk ──────────────────────────────────────────────
    upload_dir = Path(cfg.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{doc_id}{ext}"
    file_path = upload_dir / safe_name
    file_path.write_bytes(data)

    entry: dict[str, Any] = {
        "id":          doc_id,
        "name":        filename,
        "type":        doc_type,
        "size":        len(data),
        "page_count":  0,
        "status":      "processing",
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "chunks":      0,
        "file_path":   str(file_path),
        "error":       None,
    }
    upsert_doc(entry)

    try:
        # ── Load pages ────────────────────────────────────────────────────────
        if doc_type == "pdf":       pages = _load_pdf(data)
        elif doc_type == "docx":    pages = _load_docx(data)
        elif doc_type == "xlsx":    pages = _load_xlsx(data)
        elif doc_type == "csv":     pages = _load_csv(data)
        elif doc_type == "image":   
            from .ingest.pid_parser import PIDParser
            parser = PIDParser()
            result = parser.parse(data, filename)
            
            content = f"Filename: {filename}\nType: image\n\n"
            if result.raw_text: content += f"Raw Text:\n{result.raw_text}\n\n"
            if result.entities:
                content += "Entities:\n"
                for ent in result.entities:
                    content += f"- {ent['label']} ({ent['entity_type']}): {ent.get('properties', {})}\n"
                content += "\n"
            if result.relationships:
                content += "Relationships:\n"
                for rel in result.relationships:
                    content += f"- {rel['source_id']} is {rel.get('relationship_type', 'connected_to')} {rel['target_id']}\n"
                content += "\n"
            if not result.raw_text and not result.entities and not result.relationships:
                content = f"[Image file: {filename}] — No extractable data found."
            
            # Inject into Knowledge Graph
            from .graph_service import GraphService
            gs = GraphService()
            gs.add_entity(
                entity_id=f"doc_{filename}",
                entity_type="document",
                label=filename,
                source_document=filename,
                properties={"doc_type": "image", "file_path": str(file_path)}
            )
            for ent in result.entities:
                gs.add_entity(
                    entity_id=ent["id"],
                    entity_type=ent.get("entity_type", "unknown"),
                    label=ent.get("label", ent["id"]),
                    source_document=filename,
                    properties=ent.get("properties", {}),
                )
            for rel in result.relationships:
                gs.add_relationship(
                    source_id=rel["source_id"],
                    target_id=rel["target_id"],
                    rel_type=rel.get("relationship_type", "connected_to"),
                    properties=rel.get("properties", {}),
                )
            
            pages = [content]
            if "detections" in result.metadata:
                import json
                entry["detections"] = json.dumps(result.metadata["detections"])
        else:                       pages = _load_text(data)

        entry["page_count"] = len(pages)

        if not pages:
            raise ValueError("No extractable text found in document.")

        # ── Chunk ─────────────────────────────────────────────────────────────
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=cfg.CHUNK_SIZE,
            chunk_overlap=cfg.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ".", " ", ""],
        )
        docs: list[Document] = []
        for page_idx, page_text in enumerate(pages):
            for chunk in splitter.split_text(page_text):
                docs.append(Document(
                    page_content=chunk,
                    metadata={
                        "doc_id":    doc_id,
                        "source":    filename,
                        "doc_type":  doc_type,
                        "page":      page_idx + 1,
                        "file_path": str(file_path),
                    },
                ))

        if not docs:
            raise ValueError("Text splitting produced no chunks.")

        upsert_documents(docs)
        
        # Inject NER entities into Knowledge Graph for all documents
        try:
            from .graph_service import GraphService
            from .entity_extractor import EntityExtractor
            from .relationship_extractor import RelationshipExtractor
            
            gs = GraphService()
            ee = EntityExtractor()
            re = RelationshipExtractor()
            
            # Combine up to first 20 pages for extraction to prevent timeout on massive docs
            full_text = "\n".join(pages[:20])
            
            if doc_type != "image":
                gs.add_entity(
                    entity_id=f"doc_{filename}",
                    entity_type="document",
                    label=filename,
                    source_document=filename,
                    properties={"doc_type": doc_type, "file_path": str(file_path)}
                )
                ner_entities = ee.extract_all(full_text, filename)
                ner_relationships = re.extract_relationships(ner_entities, full_text, filename)
                
                for ent in ner_entities:
                    gs.add_entity(
                        entity_id=ent["id"],
                        entity_type=ent.get("entity_type", "unknown"),
                        label=ent.get("label", ent["id"]),
                        source_document=filename,
                        properties=ent.get("properties", {}),
                    )
                for rel in ner_relationships:
                    gs.add_relationship(
                        source_id=rel["source_id"],
                        target_id=rel["target_id"],
                        rel_type=rel.get("relationship_type", "connected_to"),
                        properties=rel.get("properties", {}),
                    )
        except Exception as e:
            logger.warning(f"Failed to run NER extraction for {filename}: {e}")

        entry["chunks"] = len(docs)
        entry["status"] = "ready"

    except Exception as exc:
        logger.exception("Ingestion failed for %s", filename)
        entry["status"] = "error"
        entry["error"] = str(exc)

    upsert_doc(entry)
    return entry


def remove_document(doc_id: str) -> None:
    """Delete chunks from vector store, file from disk, and DB record."""
    entry = get_doc(doc_id)
    if not entry:
        return
    delete_document_chunks(doc_id)
    if entry.get("file_path"):
        try:
            Path(entry["file_path"]).unlink(missing_ok=True)
        except Exception:
            pass
    delete_doc(doc_id)
