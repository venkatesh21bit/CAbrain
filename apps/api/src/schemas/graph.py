"""Pydantic models for Knowledge Graph API request/response."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    """A node in the knowledge graph API response."""
    id: str
    type: str                           # EntityType value
    label: str = ""                     # Human-readable label (e.g. tag_id or name)
    properties: dict = Field(default_factory=dict)
    source_documents: list[str] = Field(default_factory=list)


class GraphEdge(BaseModel):
    """An edge in the knowledge graph API response."""
    source: str
    target: str
    relationship_type: str
    properties: dict = Field(default_factory=dict)


class GraphResponse(BaseModel):
    """Full graph serialization for the API."""
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    total_nodes: int = 0
    total_edges: int = 0


class GraphSearchResult(BaseModel):
    """Search result returned by /graph/search."""
    node: GraphNode
    neighbors: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class IngestResponse(BaseModel):
    """Response from the document ingestion endpoint."""
    status: str = "success"
    filename: str
    doc_type: str
    entities_extracted: int = 0
    relationships_extracted: int = 0
    graph_nodes_total: int = 0
    graph_edges_total: int = 0


class DocumentListItem(BaseModel):
    """A document in the ingested documents list."""
    id: str
    filename: str
    doc_type: str
    ingested_at: str
    entity_count: int = 0
