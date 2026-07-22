"""
RAG-powered chat endpoint.
Returns answer + deduplicated source chunks with file_path for document serving.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from ...core.config import get_settings
from ...core.vector_db import get_vectorstore
from ...services.graph_service import extract_entities

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

SYSTEM_PROMPT = PromptTemplate(
    input_variables=["context", "question"],
    template="""You are VJbrain, an expert industrial engineering AI assistant.
You help engineers query plant documentation including P&IDs, isometrics, line lists,
compliance records, OEM manuals, work order history, and equipment failure records.

Use ONLY the information in the context below to answer. If the answer is not in the
context, say: "I could not find this information in the ingested documents."

Be precise and technical. Reference specific tag numbers, pipe IDs, equipment IDs,
work order numbers, and document names when available. Format lists clearly.
Always cite the document name and page number for any fact you state.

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
        search_type="similarity_score_threshold",
        search_kwargs={"k": cfg.TOP_K_DOCS, "score_threshold": cfg.SCORE_THRESHOLD},
    )

    if request.doc_ids:
        retriever = store.as_retriever(
            search_type="similarity",
            search_kwargs={
                "k": cfg.TOP_K_DOCS,
                "filter": {"doc_id": {"$in": request.doc_ids}},
            },
        )

    llm = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=cfg.GOOGLE_API_KEY,
        temperature=0.1,
        max_tokens=2048,
    )

    chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=retriever,
        return_source_documents=True,
        chain_type_kwargs={"prompt": SYSTEM_PROMPT},
    )

    try:
        result = chain.invoke({"query": request.question})
    except Exception as exc:
        logger.exception("LLM chain failed")
        raise HTTPException(status_code=502, detail=f"LLM error: {str(exc)}")

    answer: str = result.get("result", "")
    source_docs = result.get("source_documents", [])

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
        model="gemini-1.5-flash",
    )
