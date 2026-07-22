"""
Knowledge Graph Service — NetworkX-based graph store with JSON disk persistence.

Stores entities as nodes and relationships as edges. Automatically persists
to a JSON file after every mutation so data survives server restarts.

Also exports `extract_entities()` — a lightweight FAISS-based tag extractor
used by the RAG graph endpoint (graph_rag.py).
"""
from __future__ import annotations

import json
import os
import re
import threading
from datetime import datetime
from typing import Any, Optional

import networkx as nx
from networkx.readwrite import json_graph

# Path relative to where server.py runs (apps/api/)
DEFAULT_GRAPH_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", "data", "knowledge_graph.json"
)


class GraphService:
    """Singleton knowledge graph backed by NetworkX + JSON file."""

    _instance: Optional[GraphService] = None
    _lock = threading.Lock()

    def __new__(cls, persist_path: str | None = None):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._initialized = False
                    cls._instance = inst
        return cls._instance

    def __init__(self, persist_path: str | None = None):
        if self._initialized:
            return
        self._persist_path = os.path.abspath(persist_path or DEFAULT_GRAPH_PATH)
        os.makedirs(os.path.dirname(self._persist_path), exist_ok=True)
        self._graph = nx.DiGraph()
        self._load()
        self._initialized = True

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load(self):
        """Load graph from JSON file if it exists."""
        if os.path.exists(self._persist_path):
            try:
                with open(self._persist_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._graph = json_graph.node_link_graph(data)
                print(f"[GraphService] Loaded graph with {self._graph.number_of_nodes()} nodes, "
                      f"{self._graph.number_of_edges()} edges from {self._persist_path}")
            except Exception as e:
                print(f"[GraphService] Failed to load graph: {e}. Starting fresh.")
                self._graph = nx.DiGraph()
        else:
            print(f"[GraphService] No existing graph at {self._persist_path}. Starting fresh.")

    def _save(self):
        """Persist the current graph to disk as JSON."""
        try:
            data = json_graph.node_link_data(self._graph)
            with open(self._persist_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            print(f"[GraphService] Failed to save graph: {e}")

    # ------------------------------------------------------------------
    # Node operations
    # ------------------------------------------------------------------

    def add_entity(self, entity_id: str, entity_type: str, label: str = "",
                   source_document: str = "", properties: dict | None = None):
        """Add a node to the graph. If it exists, merges properties."""
        props = properties or {}
        if self._graph.has_node(entity_id):
            # Merge: update properties, append source_document
            existing = self._graph.nodes[entity_id]
            sources = existing.get("source_documents", [])
            if source_document and source_document not in sources:
                sources.append(source_document)
            existing["source_documents"] = sources
            # Merge properties without overwriting existing
            for k, v in props.items():
                if k not in existing or not existing[k]:
                    existing[k] = v
        else:
            self._graph.add_node(
                entity_id,
                entity_type=entity_type,
                label=label or entity_id,
                source_documents=[source_document] if source_document else [],
                created_at=datetime.utcnow().isoformat(),
                **props,
            )
        self._save()

    def merge_entity(self, entity_id: str, entity_type: str, label: str = "",
                     source_document: str = "", properties: dict | None = None):
        """Alias for add_entity — deduplicates by ID automatically."""
        self.add_entity(entity_id, entity_type, label, source_document, properties)

    def remove_entity(self, entity_id: str):
        """Remove a node and all its edges."""
        if self._graph.has_node(entity_id):
            self._graph.remove_node(entity_id)
            self._save()

    # ------------------------------------------------------------------
    # Edge operations
    # ------------------------------------------------------------------

    def add_relationship(self, source_id: str, target_id: str,
                         rel_type: str, properties: dict | None = None):
        """Add a directed edge. Both nodes must exist."""
        if not self._graph.has_node(source_id):
            print(f"[GraphService] Warning: source node '{source_id}' not found. Skipping edge.")
            return
        if not self._graph.has_node(target_id):
            print(f"[GraphService] Warning: target node '{target_id}' not found. Skipping edge.")
            return

        # Avoid duplicate edges of the same type
        if self._graph.has_edge(source_id, target_id):
            existing = self._graph.edges[source_id, target_id]
            if existing.get("relationship_type") == rel_type:
                return  # already exists

        self._graph.add_edge(
            source_id, target_id,
            relationship_type=rel_type,
            **(properties or {}),
        )
        self._save()

    # ------------------------------------------------------------------
    # Query operations
    # ------------------------------------------------------------------

    def get_node(self, node_id: str) -> dict | None:
        """Get a single node's data."""
        if self._graph.has_node(node_id):
            data = dict(self._graph.nodes[node_id])
            data["id"] = node_id
            return data
        return None

    def query_neighbors(self, node_id: str, depth: int = 1) -> dict:
        """BFS traversal returning nodes and edges within `depth` hops."""
        if not self._graph.has_node(node_id):
            return {"nodes": [], "edges": []}

        visited = set()
        frontier = {node_id}
        all_nodes = []
        all_edges = []

        for _ in range(depth):
            next_frontier = set()
            for nid in frontier:
                if nid in visited:
                    continue
                visited.add(nid)
                node_data = dict(self._graph.nodes[nid])
                node_data["id"] = nid
                all_nodes.append(node_data)

                # Outgoing
                for _, target, edge_data in self._graph.out_edges(nid, data=True):
                    all_edges.append({"source": nid, "target": target, **edge_data})
                    next_frontier.add(target)

                # Incoming
                for source, _, edge_data in self._graph.in_edges(nid, data=True):
                    all_edges.append({"source": source, "target": nid, **edge_data})
                    next_frontier.add(source)

            frontier = next_frontier - visited

        # Add remaining frontier nodes (leaf nodes at the edge of depth)
        for nid in frontier:
            if nid not in visited and self._graph.has_node(nid):
                node_data = dict(self._graph.nodes[nid])
                node_data["id"] = nid
                all_nodes.append(node_data)

        return {"nodes": all_nodes, "edges": all_edges}

    def search(self, query: str) -> list[dict]:
        """Search nodes by ID, label, or property values (case-insensitive)."""
        q = query.lower()
        results = []
        for nid, data in self._graph.nodes(data=True):
            searchable = f"{nid} {data.get('label', '')} {data.get('entity_type', '')} " \
                         f"{json.dumps(data)}"
            if q in searchable.lower():
                node = dict(data)
                node["id"] = nid
                results.append(node)
        return results

    def get_subgraph(self, doc_id: str) -> dict:
        """Get all nodes and edges that came from a specific document."""
        nodes = []
        node_ids = set()
        for nid, data in self._graph.nodes(data=True):
            sources = data.get("source_documents", [])
            if doc_id in sources:
                node = dict(data)
                node["id"] = nid
                nodes.append(node)
                node_ids.add(nid)

        edges = []
        for src, tgt, data in self._graph.edges(data=True):
            if src in node_ids or tgt in node_ids:
                edges.append({"source": src, "target": tgt, **data})

        return {"nodes": nodes, "edges": edges}

    # ------------------------------------------------------------------
    # Import / Export
    # ------------------------------------------------------------------

    def import_from_dexpi(self, dexpi_graph: list[dict], source_document: str = ""):
        """Ingest the output of our existing P&ID DEXPI serialization."""
        for item in dexpi_graph:
            cid = item.get("component_id", "")
            ctype = item.get("type", "")
            entity_type = "pipeline" if ctype == "Pipeline" else "equipment_tag"
            self.add_entity(
                entity_id=cid,
                entity_type=entity_type,
                label=cid,
                source_document=source_document,
                properties={
                    "component_type": ctype,
                    "associated_tags": item.get("associated_tags", []),
                },
            )

        # Add edges
        for item in dexpi_graph:
            cid = item.get("component_id", "")
            for connected in item.get("connected_to", []):
                self.add_relationship(cid, connected, "connected_to")

    def export_json(self) -> dict:
        """Export the full graph as a JSON-serializable dict."""
        nodes = []
        for nid, data in self._graph.nodes(data=True):
            node = dict(data)
            node["id"] = nid
            nodes.append(node)

        edges = []
        for src, tgt, data in self._graph.edges(data=True):
            edge = dict(data)
            edge["source"] = src
            edge["target"] = tgt
            edges.append(edge)

        return {
            "nodes": nodes,
            "edges": edges,
            "total_nodes": len(nodes),
            "total_edges": len(edges),
        }

    @property
    def node_count(self) -> int:
        return self._graph.number_of_nodes()

    @property
    def edge_count(self) -> int:
        return self._graph.number_of_edges()

    def clear(self):
        """Clear the entire graph (use with caution)."""
        self._graph.clear()
        self._save()


# ---------------------------------------------------------------------------
# Lightweight FAISS-based tag extractor (used by graph_rag.py)
# ---------------------------------------------------------------------------

# Regex patterns for common P&ID tag formats
_TAG_PATTERNS = [
    re.compile(r"\b\d{2}-[A-Z]{1,3}-\d{3,5}[A-Z]?\b"),   # e.g. 20-FV-1001A
    re.compile(r"\b[A-Z]{1,3}\d{3,5}[A-Z]?\b"),            # e.g. FV-1001
    re.compile(r"\b[A-Z]{1,2}-\d{2,4}-\d{3,5}\b"),         # e.g. L-20-2001
    re.compile(r"\b\d+\"-[A-Z]+-\d+-[A-Z\d-]+\b"),         # pipe IDs
]


def extract_entities(chunks: list[dict]) -> dict[str, Any]:
    """Return nodes + edges extracted from retrieved text chunks."""
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    for chunk in chunks:
        text = chunk.get("content", "")
        source = chunk.get("source", "unknown")

        found_tags: list[str] = []
        for pattern in _TAG_PATTERNS:
            found_tags.extend(pattern.findall(text))

        for tag in set(found_tags):
            if tag not in nodes:
                nodes[tag] = {"id": tag, "label": tag, "source": source, "type": "tag"}

        # Connect co-occurring tags in the same chunk
        unique = list(set(found_tags))
        for i in range(len(unique)):
            for j in range(i + 1, len(unique)):
                edges.append({
                    "source": unique[i],
                    "target": unique[j],
                    "type": "co-occurrence",
                    "chunk_source": source,
                })

    return {"nodes": list(nodes.values()), "edges": edges}
