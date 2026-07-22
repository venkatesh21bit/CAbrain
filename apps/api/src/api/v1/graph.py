"""Knowledge-graph endpoint — returns entity graph for all ingested docs."""
from fastapi import APIRouter
from ...core.vector_db import get_vectorstore
from ...services.graph_service import extract_entities

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("/")
async def get_graph():
    store = get_vectorstore()
    if store is None:
        return {"nodes": [], "edges": []}

    # Sample a broad set of chunks to build the entity graph
    docs = store.similarity_search("valve instrument equipment line pipe", k=50)
    chunks = [{"content": d.page_content, "source": d.metadata.get("source", "")} for d in docs]
    return extract_entities(chunks)
