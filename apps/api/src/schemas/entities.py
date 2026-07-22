"""Pydantic models for all extractable entity types."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class EntityType(str, Enum):
    EQUIPMENT_TAG = "equipment_tag"
    PROCESS_PARAMETER = "process_parameter"
    REGULATORY_REFERENCE = "regulatory_reference"
    PERSONNEL = "personnel"
    DATE = "date"
    PIPELINE = "pipeline"
    DOCUMENT = "document"


class RelationshipType(str, Enum):
    CONNECTED_TO = "connected_to"          # Equipment ↔ Pipeline
    ASSOCIATED_WITH = "associated_with"    # Tag ↔ Equipment
    MENTIONED_IN = "mentioned_in"          # Entity ↔ Document
    PARAMETER_OF = "parameter_of"          # Parameter ↔ Equipment
    REFERENCES = "references"              # Document ↔ Regulatory ref
    AUTHORED_BY = "authored_by"            # Document ↔ Personnel
    DATED = "dated"                        # Entity ↔ Date
    CO_OCCURS_WITH = "co_occurs_with"      # Entity ↔ Entity (same sentence)


class BaseEntity(BaseModel):
    """Base for all entities that become nodes in the knowledge graph."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    entity_type: EntityType
    source_document: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    properties: dict = Field(default_factory=dict)


class EquipmentTag(BaseEntity):
    entity_type: EntityType = EntityType.EQUIPMENT_TAG
    tag_id: str                     # e.g. "XV-101"
    equipment_type: str = ""        # e.g. "Ball Valve"
    description: str = ""


class ProcessParameter(BaseEntity):
    entity_type: EntityType = EntityType.PROCESS_PARAMETER
    name: str                       # e.g. "Operating Pressure"
    value: str = ""                 # e.g. "150"
    unit: str = ""                  # e.g. "psi"
    associated_equipment: str = ""  # tag of related equipment


class RegulatoryReference(BaseEntity):
    entity_type: EntityType = EntityType.REGULATORY_REFERENCE
    standard_id: str                # e.g. "API 521"
    clause: str = ""                # e.g. "Section 4.2"
    description: str = ""


class Personnel(BaseEntity):
    entity_type: EntityType = EntityType.PERSONNEL
    name: str
    role: str = ""
    department: str = ""


class DateEntity(BaseEntity):
    entity_type: EntityType = EntityType.DATE
    date_value: str                 # ISO string or raw text
    context: str = ""               # e.g. "commissioning date"


class PipelineEntity(BaseEntity):
    entity_type: EntityType = EntityType.PIPELINE
    pipe_id: str                    # e.g. "PIPE-0864"
    connected_equipment: list[str] = Field(default_factory=list)


class DocumentEntity(BaseEntity):
    entity_type: EntityType = EntityType.DOCUMENT
    filename: str
    doc_type: str = ""              # "pid", "pdf", "xlsx", "eml", "scan"
    ingested_at: datetime = Field(default_factory=datetime.utcnow)
    source_path: str = ""


class Relationship(BaseModel):
    """An edge in the knowledge graph."""
    source_id: str
    target_id: str
    relationship_type: RelationshipType
    properties: dict = Field(default_factory=dict)
    source_document: Optional[str] = None
