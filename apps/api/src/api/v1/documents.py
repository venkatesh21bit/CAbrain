"""Document upload and library endpoints."""
from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from ...services.rag_service import get_all_documents, get_document, ingest_document
from ...core.vector_db import delete_document

router = APIRouter(prefix="/documents", tags=["documents"])
_executor = ThreadPoolExecutor(max_workers=4)


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Accept any document type, ingest asynchronously, return doc entry.
    Runs the CPU-bound ingestion in a thread pool so it doesn't block the
    event loop.
    """
    MAX_BYTES = 50 * 1024 * 1024  # 50 MB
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
    return {"documents": get_all_documents()}


@router.get("/{doc_id}")
async def get_document_status(doc_id: str):
    entry = get_document(doc_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Document not found.")
    return entry


@router.delete("/{doc_id}")
async def remove_document(doc_id: str):
    entry = get_document(doc_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Document not found.")
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(_executor, lambda: delete_document(doc_id))
    # Remove from registry
    from ...services.rag_service import _registry
    _registry.pop(doc_id, None)
    return {"status": "deleted", "doc_id": doc_id}
