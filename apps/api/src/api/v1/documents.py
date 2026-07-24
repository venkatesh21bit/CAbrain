"""
RAG document upload, list, status, serve, and delete endpoints.

Entity-extraction / knowledge-graph ingest endpoints are in documents_graph.py.
"""
from __future__ import annotations

import asyncio
import mimetypes
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from ...core.database import get_doc, list_docs
from ...services.rag_service import get_document, ingest_document, remove_document

router = APIRouter(prefix="/documents", tags=["documents"])
_executor = ThreadPoolExecutor(max_workers=4)

MAX_BYTES = 50 * 1024 * 1024  # 50 MB


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 50 MB limit.")
    loop = asyncio.get_event_loop()
    entry = await loop.run_in_executor(
        _executor,
        lambda: ingest_document(file.filename or "upload", data),
    )
    status_code = 200 if entry["status"] in ("ready", "processing") else 422
    return JSONResponse(content=entry, status_code=status_code)


@router.get("/")
async def list_documents():
    return {"documents": list_docs()}


@router.get("/{doc_id}/status")
async def get_document_status(doc_id: str):
    entry = get_doc(doc_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Document not found.")
    return entry


@router.get("/{doc_id}/serve")
async def serve_document(doc_id: str):
    """Serve the original uploaded file for in-browser viewing."""
    entry = get_doc(doc_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Document not found.")
    file_path = entry.get("file_path")
    if not file_path or not Path(file_path).exists():
        raise HTTPException(status_code=404, detail="File not found on disk.")
    mime, _ = mimetypes.guess_type(entry["name"])
    mime = mime or "application/octet-stream"
    return FileResponse(
        path=file_path,
        media_type=mime,
        filename=entry["name"],
        headers={"Content-Disposition": f'inline; filename="{entry["name"]}"'},
    )


@router.get("/{doc_id}/detections")
async def get_document_detections(doc_id: str):
    """Return JSON parsed detections for an image if available."""
    entry = get_doc(doc_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Document not found.")
    detections = entry.get("detections")
    if not detections:
        return {"detections": []}
    import json
    try:
        return {"detections": json.loads(detections)}
    except Exception:
        return {"detections": []}


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    entry = get_doc(doc_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Document not found.")
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(_executor, lambda: remove_document(doc_id))
    return {"status": "deleted", "doc_id": doc_id}
