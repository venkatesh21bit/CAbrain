"""
FAISS-based RAG entity extraction — a lightweight graph view over the vector store.
The full NetworkX knowledge graph API is in graph.py.
"""
from fastapi import APIRouter
from ...core.vector_db import get_vectorstore
from ...services.graph_service import extract_entities

router = APIRouter(prefix="/graph-rag", tags=["graph-rag"])


@router.get("/")
async def get_rag_graph():
    store = get_vectorstore()
    if store is None:
        return {"nodes": [], "edges": []}
    docs = store.similarity_search("valve instrument equipment line pipe", k=50)
    chunks = [{"content": d.page_content, "source": d.metadata.get("source", "")} for d in docs]
    return extract_entities(chunks)
