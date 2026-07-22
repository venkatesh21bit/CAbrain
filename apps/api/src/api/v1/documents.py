"""
Document Ingestion API — endpoints for uploading documents and extracting entities.
"""
from __future__ import annotations

import os
import uuid
from datetime import datetime

from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from ...services.graph_service import GraphService
from ...services.entity_extractor import EntityExtractor
from ...services.relationship_extractor import RelationshipExtractor
from ...services.ingest.pdf_parser import PDFParser
from ...services.ingest.spreadsheet_parser import SpreadsheetParser
from ...services.ingest.email_parser import EmailParser
from ...services.ingest.scanned_form_parser import ScannedFormParser

router = APIRouter(prefix="/documents", tags=["Documents"])

# Initialize parsers and services
PARSERS = [PDFParser(), SpreadsheetParser(), EmailParser(), ScannedFormParser()]
entity_extractor = EntityExtractor()
relationship_extractor = RelationshipExtractor()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _get_graph_service() -> GraphService:
    """Get or create the singleton GraphService."""
    return GraphService()


@router.post("/ingest")
async def ingest_document(file: UploadFile = File(...)):
    """
    Upload and ingest any supported document type.
    Extracts entities and relationships into the knowledge graph.
    """
    file_bytes = await file.read()
    filename = file.filename or "unknown"

    # Find a suitable parser
    parser = None
    for p in PARSERS:
        if p.can_handle(filename):
            parser = p
            break

    if parser is None:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {filename}")

    # Save file to uploads
    save_path = os.path.join(UPLOAD_DIR, filename)
    with open(save_path, "wb") as f:
        f.write(file_bytes)

    # Parse the document
    parse_result = parser.parse(file_bytes, filename)

    # Create a document entity
    doc_id = f"doc_{filename}"
    gs = _get_graph_service()
    gs.add_entity(
        entity_id=doc_id,
        entity_type="document",
        label=filename,
        source_document=filename,
        properties={
            "doc_type": parse_result.metadata.get("doc_type", "unknown"),
            "ingested_at": datetime.utcnow().isoformat(),
            "file_path": save_path,
        },
    )

    # Extract entities from raw text via regex NER
    ner_entities = entity_extractor.extract_all(parse_result.raw_text, filename)

    # Combine parser-extracted entities with NER entities
    all_entities = parse_result.entities + ner_entities

    # Extract relationships
    all_relationships = relationship_extractor.extract_relationships(
        all_entities, parse_result.raw_text, filename
    )
    # Also include parser-extracted relationships
    all_relationships.extend(parse_result.relationships)

    # Feed everything into the knowledge graph
    for ent in all_entities:
        gs.add_entity(
            entity_id=ent["id"],
            entity_type=ent.get("entity_type", "unknown"),
            label=ent.get("label", ent["id"]),
            source_document=filename,
            properties=ent.get("properties", {}),
        )

    for rel in all_relationships:
        gs.add_relationship(
            source_id=rel["source_id"],
            target_id=rel["target_id"],
            rel_type=rel["relationship_type"],
            properties=rel.get("properties", {}),
        )

    return JSONResponse(content={
        "status": "success",
        "filename": filename,
        "doc_type": parse_result.metadata.get("doc_type", "unknown"),
        "entities_extracted": len(all_entities),
        "relationships_extracted": len(all_relationships),
        "graph_nodes_total": gs.node_count,
        "graph_edges_total": gs.edge_count,
    })


@router.get("")
async def list_documents():
    """List all ingested documents."""
    gs = _get_graph_service()
    documents = []
    for nid, data in gs._graph.nodes(data=True):
        if data.get("entity_type") == "document":
            documents.append({
                "id": nid,
                "filename": data.get("label", nid),
                "doc_type": data.get("doc_type", "unknown"),
                "ingested_at": data.get("ingested_at", ""),
            })
    return JSONResponse(content={"documents": documents})
