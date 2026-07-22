"""
Knowledge Graph API — endpoints for querying the unified NetworkX knowledge graph.

The FAISS-based RAG entity extraction helper is preserved in graph_rag.py.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from ...services.graph_service import GraphService

router = APIRouter(prefix="/graph", tags=["Knowledge Graph"])


def _get_graph_service() -> GraphService:
    """Get or create the singleton GraphService."""
    return GraphService()


@router.get("")
async def get_full_graph():
    """Return the full knowledge graph as JSON (nodes + edges)."""
    gs = _get_graph_service()
    export = gs.export_json()
    return JSONResponse(content=export)


@router.get("/node/{node_id}")
async def get_node(node_id: str, depth: int = Query(1, ge=1, le=5)):
    """
    Get a specific node and its neighbors within `depth` hops.
    """
    gs = _get_graph_service()
    node = gs.get_node(node_id)
    if node is None:
        raise HTTPException(status_code=404, detail=f"Node '{node_id}' not found")

    result = gs.query_neighbors(node_id, depth=depth)
    return JSONResponse(content={
        "node": node,
        "neighbors": result["nodes"],
        "edges": result["edges"],
    })


@router.get("/search")
async def search_graph(q: str = Query(..., min_length=1)):
    """
    Search nodes by ID, label, or property values (case-insensitive).
    """
    gs = _get_graph_service()
    results = gs.search(q)

    if not results:
        return JSONResponse(content={"results": [], "total": 0})

    # For each result, also get its immediate edges
    enriched = []
    for node in results:
        nid = node["id"]
        neighbors = gs.query_neighbors(nid, depth=1)
        enriched.append({
            "node": node,
            "neighbors": neighbors["nodes"],
            "edges": neighbors["edges"],
        })

    return JSONResponse(content={"results": enriched, "total": len(enriched)})


@router.get("/subgraph/{doc_id}")
async def get_document_subgraph(doc_id: str):
    """
    Get the subgraph of all nodes and edges from a specific document.
    """
    gs = _get_graph_service()
    subgraph = gs.get_subgraph(doc_id)
    return JSONResponse(content={
        "doc_id": doc_id,
        "nodes": subgraph["nodes"],
        "edges": subgraph["edges"],
        "total_nodes": len(subgraph["nodes"]),
        "total_edges": len(subgraph["edges"]),
    })


@router.get("/stats")
async def get_graph_stats():
    """Return summary statistics about the knowledge graph."""
    gs = _get_graph_service()
    export = gs.export_json()

    # Count by entity type
    type_counts = {}
    for node in export["nodes"]:
        t = node.get("entity_type", "unknown")
        type_counts[t] = type_counts.get(t, 0) + 1

    # Count by relationship type
    rel_counts = {}
    for edge in export["edges"]:
        r = edge.get("relationship_type", "unknown")
        rel_counts[r] = rel_counts.get(r, 0) + 1

    # Count unique source documents
    all_sources = set()
    for node in export["nodes"]:
        for src in node.get("source_documents", []):
            all_sources.add(src)

    return JSONResponse(content={
        "total_nodes": export["total_nodes"],
        "total_edges": export["total_edges"],
        "entity_type_counts": type_counts,
        "relationship_type_counts": rel_counts,
        "unique_documents": len(all_sources),
        "documents": list(all_sources),
    })
