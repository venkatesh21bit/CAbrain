"""
Maintenance Intelligence & Root Cause Analysis (RCA) Agent.

Fuses work order history, equipment failure records, OEM manuals,
inspection findings, and real-time operating conditions to generate:
  - Predictive maintenance recommendations
  - Root Cause Analysis support
  - Optimised maintenance schedules
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from ...core.config import get_settings
from ...core.vector_db import get_vectorstore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/rca", tags=["rca"])

# ── Prompts ───────────────────────────────────────────────────────────────────

RCA_PROMPT = PromptTemplate(
    input_variables=["context", "equipment_id", "symptoms", "operating_conditions", "topology"],
    template="""You are VJbrain RCA Agent — an industrial maintenance intelligence system.
You have access to work order history, equipment failure records, OEM manuals, and
inspection findings from the plant knowledge base.

Perform a structured Root Cause Analysis for the following equipment fault.

Equipment ID: {equipment_id}
Reported Symptoms: {symptoms}
Operating Conditions: {operating_conditions}

Equipment Topology / Relationships:
{topology}

Relevant knowledge base context:
{context}

Respond with a structured JSON object ONLY — no markdown fencing — with this exact shape:
{{
  "probable_causes": [
    {{"rank": 1, "cause": "...", "evidence": "...", "confidence": 0.0}}
  ],
  "immediate_actions": ["..."],
  "maintenance_recommendations": [
    {{"action": "...", "priority": "critical|high|medium|low", "timeframe": "..."}}
  ],
  "parts_to_inspect": ["..."],
  "relevant_documents": ["..."],
  "estimated_downtime_hours": 0,
  "recurrence_risk": "high|medium|low",
  "rca_summary": "..."
}}""",
)

MAINTENANCE_PROMPT = PromptTemplate(
    input_variables=["context", "equipment_ids", "timeframe", "topology"],
    template="""You are VJbrain Maintenance Intelligence Agent.
Using the plant knowledge base, generate an optimised predictive maintenance schedule.

Equipment IDs: {equipment_ids}
Planning Timeframe: {timeframe}

Equipment Topology / Relationships:
{topology}

Knowledge base context:
{context}

Respond with a structured JSON object ONLY — no markdown fencing — with this exact shape:
{{
  "schedule": [
    {{
      "equipment_id": "...",
      "task": "...",
      "type": "predictive|preventive|corrective|inspection",
      "priority": "critical|high|medium|low",
      "due_date": "...",
      "estimated_hours": 0,
      "parts_required": ["..."],
      "procedure_reference": "..."
    }}
  ],
  "risk_summary": {{
    "high_risk_equipment": ["..."],
    "overdue_items": ["..."],
    "cost_estimate_usd": 0
  }},
  "recommendations": ["..."]
}}""",
)


# ── Request / Response models ─────────────────────────────────────────────────

class RCARequest(BaseModel):
    equipment_id: str = Field(..., min_length=1, max_length=200)
    symptoms: str = Field(..., min_length=5, max_length=2000)
    operating_conditions: str = Field(default="Normal operating conditions")
    doc_ids: list[str] = Field(default_factory=list)


class MaintenanceRequest(BaseModel):
    equipment_ids: list[str] = Field(..., min_items=1)
    timeframe: str = Field(default="next 30 days")
    doc_ids: list[str] = Field(default_factory=list)


class ProbableCause(BaseModel):
    rank: int
    cause: str
    evidence: str
    confidence: float


class MaintenanceTask(BaseModel):
    equipment_id: str
    task: str
    type: str
    priority: str
    due_date: str
    estimated_hours: float
    parts_required: list[str]
    procedure_reference: str


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_llm(cfg) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-3-flash-preview",
        google_api_key=cfg.GOOGLE_API_KEY,
        temperature=0.05,
        max_tokens=4096,
    ).with_fallbacks([
        ChatGoogleGenerativeAI(
            model="gemini-3.5-flash",
            google_api_key=cfg.GOOGLE_API_KEY,
            temperature=0.05,
            max_tokens=4096,
        )
    ])


def _retrieve_context(query: str, doc_ids: list[str], k: int = 20) -> tuple[str, list[dict], list[dict]]:
    """Retrieve relevant chunks and return (context_string, source_list, chunk_dicts)."""
    store = get_vectorstore()
    if store is None:
        return "", [], []

    if doc_ids:
        retriever = store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 20, "filter": {"doc_id": {"$in": doc_ids}}},
        )
    else:
        retriever = store.as_retriever(
            search_type="similarity_score_threshold",
            search_kwargs={"k": k, "score_threshold": 0.15},
        )

    docs = retriever.invoke(query)
    context = "\n\n---\n\n".join(
        f"[{d.metadata.get('source', 'unknown')} p.{d.metadata.get('page', 1)}]\n{d.page_content}"
        for d in docs
    )
    sources = [
        {
            "source": d.metadata.get("source", ""),
            "page": d.metadata.get("page", 1),
            "doc_id": d.metadata.get("doc_id", ""),
            "doc_type": d.metadata.get("doc_type", ""),
            "file_path": d.metadata.get("file_path"),
        }
        for d in docs
    ]
    chunk_dicts = [{"content": d.page_content, "source": d.metadata.get("source", "")} for d in docs]
    return context, sources, chunk_dicts


def _parse_json_response(text: Any) -> dict:
    import json, re
    if isinstance(text, list):
        text = "".join(chunk.get("text", "") if isinstance(chunk, dict) else str(chunk) for chunk in text)
    text = str(text).strip()
    # Strip any accidental markdown fences
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    return json.loads(text)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/analyze")
async def run_rca(request: RCARequest):
    from ...services.graph_service import extract_entities
    
    cfg = get_settings()
    if not cfg.GOOGLE_API_KEY:
        raise HTTPException(status_code=503, detail="GOOGLE_API_KEY not configured.")

    query = f"equipment {request.equipment_id} failure {request.symptoms} maintenance history inspection"
    context, sources, chunk_dicts = _retrieve_context(query, request.doc_ids)

    if not context:
        context = "No relevant documents found in knowledge base."

    topology = str(extract_entities(chunk_dicts)) if chunk_dicts else "{}"

    llm = _get_llm(cfg)
    prompt_text = RCA_PROMPT.format(
        context=context,
        equipment_id=request.equipment_id,
        symptoms=request.symptoms,
        operating_conditions=request.operating_conditions,
        topology=topology,
    )

    try:
        response = llm.invoke(prompt_text)
        result = _parse_json_response(response.content)
    except Exception as exc:
        logger.exception("RCA LLM failed")
        raise HTTPException(status_code=502, detail=f"RCA analysis failed: {exc}")

    return {
        "equipment_id": request.equipment_id,
        "analysis": result,
        "sources": sources,
        "model": "gemini-3-flash-preview",
    }


@router.post("/maintenance-schedule")
async def generate_schedule(request: MaintenanceRequest):
    from ...services.graph_service import extract_entities
    
    cfg = get_settings()
    if not cfg.GOOGLE_API_KEY:
        raise HTTPException(status_code=503, detail="GOOGLE_API_KEY not configured.")

    equipment_str = ", ".join(request.equipment_ids)
    query = f"maintenance schedule inspection {equipment_str} work order history OEM manual"
    context, sources, chunk_dicts = _retrieve_context(query, request.doc_ids)

    if not context:
        context = "No relevant documents found in knowledge base."

    topology = str(extract_entities(chunk_dicts)) if chunk_dicts else "{}"

    llm = _get_llm(cfg)
    prompt_text = MAINTENANCE_PROMPT.format(
        context=context,
        equipment_ids=equipment_str,
        timeframe=request.timeframe,
        topology=topology,
    )

    try:
        response = llm.invoke(prompt_text)
        result = _parse_json_response(response.content)
    except Exception as exc:
        logger.exception("Maintenance schedule LLM failed")
        raise HTTPException(status_code=502, detail=f"Schedule generation failed: {exc}")

    return {
        "equipment_ids": request.equipment_ids,
        "timeframe": request.timeframe,
        "schedule": result,
        "sources": sources,
        "model": "gemini-3-flash-preview",
    }
