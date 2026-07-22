"""
Lightweight knowledge-graph extraction layer.
Extracts tag mentions (instrument tags, pipe IDs, equipment tags) from
retrieved context chunks and returns them as nodes/edges for the UI.
"""
from __future__ import annotations

import re
from typing import Any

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
