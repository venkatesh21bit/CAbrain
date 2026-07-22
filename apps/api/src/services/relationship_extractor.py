"""
Relationship Extractor — determines relationships between extracted entities.

Strategies:
1. Proximity-based: Entities co-occurring in the same sentence are linked.
2. Cross-document: Same entity ID in multiple documents gets a MENTIONED_IN edge.
3. Parameter association: Parameters near equipment tags are linked.
"""
from __future__ import annotations

import re
from typing import Optional


def split_sentences(text: str) -> list[str]:
    """Split text into rough sentences."""
    # Split on period, newline, or pipe (spreadsheet delimiter)
    parts = re.split(r'[.\n|]+', text)
    return [s.strip() for s in parts if s.strip()]


class RelationshipExtractor:
    """Extract relationships between entities based on text proximity."""

    def extract_relationships(self, entities: list[dict], raw_text: str,
                              source_document: str = "") -> list[dict]:
        """
        Given a list of entities and the raw text they were extracted from,
        determine relationships between them.
        """
        relationships = []

        sentences = split_sentences(raw_text)

        # Build a map: entity_id -> entity
        entity_map = {e["id"]: e for e in entities}

        # Strategy 1: Co-occurrence in the same sentence
        for sentence in sentences:
            entities_in_sentence = []
            for ent in entities:
                eid = ent["id"]
                label = ent.get("label", eid)
                # Check if the entity label appears in this sentence
                if label in sentence or eid in sentence:
                    entities_in_sentence.append(ent)

            # Link all co-occurring entities
            for i in range(len(entities_in_sentence)):
                for j in range(i + 1, len(entities_in_sentence)):
                    e1 = entities_in_sentence[i]
                    e2 = entities_in_sentence[j]

                    # Determine relationship type based on entity types
                    rel_type = self._infer_relationship_type(e1, e2)

                    relationships.append({
                        "source_id": e1["id"],
                        "target_id": e2["id"],
                        "relationship_type": rel_type,
                        "properties": {
                            "method": "co_occurrence",
                            "context": sentence[:100],
                        },
                        "source_document": source_document,
                    })

        # Strategy 2: Parameter -> Equipment association
        equipment_tags = [e for e in entities if e["entity_type"] == "equipment_tag"]
        parameters = [e for e in entities if e["entity_type"] == "process_parameter"]

        for param in parameters:
            context = param.get("properties", {}).get("context", "")
            for eq in equipment_tags:
                if eq["id"] in context or eq.get("label", "") in context:
                    relationships.append({
                        "source_id": param["id"],
                        "target_id": eq["id"],
                        "relationship_type": "parameter_of",
                        "properties": {"method": "context_proximity"},
                        "source_document": source_document,
                    })

        # Strategy 3: Document -> Entity (MENTIONED_IN)
        if source_document:
            for ent in entities:
                relationships.append({
                    "source_id": ent["id"],
                    "target_id": source_document,
                    "relationship_type": "mentioned_in",
                    "properties": {"method": "document_membership"},
                    "source_document": source_document,
                })

        # Deduplicate
        seen = set()
        unique = []
        for rel in relationships:
            key = (rel["source_id"], rel["target_id"], rel["relationship_type"])
            if key not in seen:
                seen.add(key)
                unique.append(rel)

        return unique

    def _infer_relationship_type(self, e1: dict, e2: dict) -> str:
        """Infer the relationship type based on entity type pairs."""
        types = {e1["entity_type"], e2["entity_type"]}

        if "equipment_tag" in types and "pipeline" in types:
            return "connected_to"
        elif "equipment_tag" in types and "process_parameter" in types:
            return "parameter_of"
        elif "equipment_tag" in types and "regulatory_reference" in types:
            return "references"
        elif "equipment_tag" in types and "date" in types:
            return "dated"
        elif "equipment_tag" in types and "personnel" in types:
            return "associated_with"
        else:
            return "co_occurs_with"
