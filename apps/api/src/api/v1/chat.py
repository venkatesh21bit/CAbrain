"""
RAG-powered chat endpoint.
Returns answer + deduplicated source chunks with file_path for document serving.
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
from ...services.graph_service import extract_entities, GraphService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

SYSTEM_PROMPT = PromptTemplate(
    input_variables=["context", "question"],
    template="""You are VJbrain, an expert industrial engineering AI assistant.
You help engineers query plant documentation including P&IDs, isometrics, line lists,
compliance records, OEM manuals, work order history, and equipment failure records.

Use ONLY the information in the context below to answer. If the exact answer is not in the
context, state clearly that you could not find the specific information. However, you MUST then provide a helpful summary of the related information that you DID find in the context.

Be precise and technical. Reference specific tag numbers, pipe IDs, equipment IDs,
work order numbers, and document names when available. 
CRITICAL: NEVER use angle brackets (like <text>) for ANYTHING in your response, as it breaks the UI rendering. Always use markdown backticks (like `text`) instead for names, tags, IDs, and categories.
CRITICAL: Do NOT "think out loud", include inner monologue (e.g., "Wait, let me check..."), or write meta-commentary. Output ONLY the final, professional response.
Format lists clearly. Always cite the document name and page number for any fact you state.

Context:
{context}

Question: {question}

Answer:""",
)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    doc_ids: list[str] = Field(default_factory=list)


class SourceChunk(BaseModel):
    content: str
    source: str
    page: int
    doc_type: str
    doc_id: str
    file_path: str | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]
    graph: dict[str, Any]
    model: str


@router.post("/query", response_model=ChatResponse)
async def query(request: ChatRequest):
    cfg = get_settings()

    if not cfg.GOOGLE_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GOOGLE_API_KEY not configured.",
        )

    store = get_vectorstore()
    if store is None:
        raise HTTPException(
            status_code=404,
            detail="No documents ingested yet. Upload documents first.",
        )

    retriever = store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 20}, # Increased k to 20 for broader context retrieval
    )

    if request.doc_ids:
        retriever = store.as_retriever(
            search_type="similarity",
            search_kwargs={
                "k": 20,
                "filter": {"doc_id": {"$in": request.doc_ids}},
            },
        )

    llm = ChatGoogleGenerativeAI(
        model="gemini-3-flash-preview",
        google_api_key=cfg.GOOGLE_API_KEY,
        temperature=0.1,
        max_tokens=2048,
    ).with_fallbacks([
        ChatGoogleGenerativeAI(
            model="gemini-3.5-flash",
            google_api_key=cfg.GOOGLE_API_KEY,
            temperature=0.1,
            max_tokens=2048,
        )
    ])

    try:
        source_docs = retriever.invoke(request.question)
        context = "\n\n".join([doc.page_content for doc in source_docs])
        
        # Inject Knowledge Graph data into context
        gs = GraphService()
        seen_sources = set()
        
        sources_to_fetch = []
        
        # 1. Sources from FAISS chunks
        for doc in source_docs:
            src = doc.metadata.get("source")
            if src: sources_to_fetch.append(src)
            
        # 2. Sources from UI filters (doc_ids)
        from ...core.database import get_doc, list_docs
        if request.doc_ids:
            for d_id in request.doc_ids:
                d_record = get_doc(d_id)
                if d_record and d_record.get("name"):
                    sources_to_fetch.append(d_record.get("name"))
                    
        # 3. Sources mentioned in the question itself
        for d_record in list_docs():
            src = d_record.get("name")
            if src and src.lower() in request.question.lower():
                sources_to_fetch.append(src)
                
        # Fetch and format subgraphs
        for src in sources_to_fetch:
            if src not in seen_sources:
                seen_sources.add(src)
                subgraph = gs.get_subgraph(src)
                if subgraph and subgraph.get("nodes"):
                    context += f"\n\n--- Structured P&ID Graph Data for {src} ---\n"
                    for node in subgraph["nodes"]:
                        node_type = node.get("entity_type", "unknown")
                        label = node.get("label", node.get("id", ""))
                        
                        edges = [e for e in subgraph["edges"] if e["source"] == node["id"]]
                        connections = ", ".join([e["target"] for e in edges])
                        
                        desc = f"- Component ID: `{label}` (Type: {node_type})"
                        if connections:
                            desc += f" | Connected to: {connections}"
                        context += desc + "\n"
                        
        prompt_val = SYSTEM_PROMPT.format(context=context, question=request.question)
        
        ai_msg = llm.invoke(prompt_val)
        if isinstance(ai_msg.content, list):
            answer = "".join(chunk.get("text", "") if isinstance(chunk, dict) else str(chunk) for chunk in ai_msg.content)
        else:
            answer = str(ai_msg.content)
            
        # Guarantee no invisible HTML tags reach the frontend markdown parser
        answer = answer.replace("<", "`").replace(">", "`")
    except Exception as exc:
        logger.exception("LLM chain failed")
        raise HTTPException(status_code=502, detail=f"LLM error: {str(exc)}")



    seen: set[str] = set()
    sources: list[SourceChunk] = []
    chunk_dicts: list[dict] = []

    for doc in source_docs:
        key = doc.page_content[:80]
        if key in seen:
            continue
        seen.add(key)
        meta = doc.metadata
        sources.append(SourceChunk(
            content=doc.page_content[:600],
            source=meta.get("source", "unknown"),
            page=meta.get("page", 1),
            doc_type=meta.get("doc_type", "text"),
            doc_id=meta.get("doc_id", ""),
            file_path=meta.get("file_path"),
        ))
        chunk_dicts.append({"content": doc.page_content, "source": meta.get("source", "")})

    graph = extract_entities(chunk_dicts)

    return ChatResponse(
        answer=answer,
        sources=sources,
        graph=graph,
        model="gemini-3-flash-preview",
    )


@router.get("/suggestions")
async def get_suggestions():
    from ...core.database import list_docs
    import random
    
    docs = list_docs()
    
    # Generic fallbacks
    fallbacks = [
        "What plant safety procedures are currently in place?",
        "Show compliance status for instruments",
        "Summarize the general maintenance guidelines"
    ]
    
    if not docs:
        return {"suggestions": fallbacks}
        
    suggestions = []
    
    # Generate 3 rule-based suggestions based on recently uploaded docs
    for doc in docs[:5]: # look at the 5 most recent
        name = doc.get("name", "document")
        ext = name.split(".")[-1].lower() if "." in name else ""
        
        if ext in ["jpg", "jpeg", "png", "dwg"]:
            suggestions.extend([
                f"List all valves shown in {name}",
                f"What equipment is connected to the main line in {name}?",
                f"Identify the transmitters and gauges in {name}"
            ])
        elif ext in ["pdf", "docx", "txt"]:
            suggestions.extend([
                f"What are the maintenance steps outlined in {name}?",
                f"Summarize the compliance requirements from {name}",
                f"What is the safety protocol in {name}?"
            ])
        elif ext in ["csv", "xlsx"]:
            suggestions.extend([
                f"What is the total count of items in {name}?",
                f"Summarize the data presented in {name}"
            ])
        else:
            suggestions.append(f"What information is available in {name}?")
            
    if not suggestions:
        return {"suggestions": fallbacks}
        
    # Pick 3 random, unique suggestions
    selected = random.sample(suggestions, min(3, len(suggestions)))
    return {"suggestions": selected}
