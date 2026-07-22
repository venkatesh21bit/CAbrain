"""
FAISS-backed vector store singleton.
Thread-safe for concurrent FastAPI requests.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Optional

from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from .config import get_settings

_lock = threading.Lock()
_store: Optional[FAISS] = None


def _embeddings() -> GoogleGenerativeAIEmbeddings:
    cfg = get_settings()
    return GoogleGenerativeAIEmbeddings(
        model="models/text-embedding-004",
        google_api_key=cfg.GOOGLE_API_KEY,
    )


def get_vectorstore() -> Optional[FAISS]:
    global _store
    cfg = get_settings()
    vs_path = Path(cfg.VECTORSTORE_DIR)
    with _lock:
        if _store is not None:
            return _store
        index_file = vs_path / "index.faiss"
        if index_file.exists():
            _store = FAISS.load_local(
                str(vs_path),
                _embeddings(),
                allow_dangerous_deserialization=True,
            )
        return _store


def upsert_documents(docs) -> None:
    """Add LangChain Document objects to the store, persisting to disk."""
    global _store
    cfg = get_settings()
    vs_path = Path(cfg.VECTORSTORE_DIR)
    vs_path.mkdir(parents=True, exist_ok=True)

    with _lock:
        emb = _embeddings()
        if _store is None:
            index_file = vs_path / "index.faiss"
            if index_file.exists():
                _store = FAISS.load_local(
                    str(vs_path), emb, allow_dangerous_deserialization=True
                )
            else:
                _store = FAISS.from_documents(docs, emb)
                _store.save_local(str(vs_path))
                return

        _store.add_documents(docs)
        _store.save_local(str(vs_path))


def delete_document(doc_id: str) -> None:
    """Remove all chunks whose metadata doc_id matches."""
    global _store
    cfg = get_settings()
    vs_path = Path(cfg.VECTORSTORE_DIR)

    with _lock:
        if _store is None:
            return
        ids_to_delete = [
            k
            for k, v in _store.docstore._dict.items()
            if v.metadata.get("doc_id") == doc_id
        ]
        if ids_to_delete:
            _store.delete(ids_to_delete)
            _store.save_local(str(vs_path))
