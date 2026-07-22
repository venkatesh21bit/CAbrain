"""VJbrain API — Universal Document Ingestion & Knowledge Graph + RCA Agent"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import get_settings
from .core.database import init_db
from .api.v1 import documents, chat, graph, rca

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

cfg = get_settings()

app = FastAPI(
    title="VJbrain Knowledge API",
    description="Universal Document Ingestion, Knowledge Graph & RCA Agent for industrial plant documentation.",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Ensure storage dirs exist and DB is initialised
Path(cfg.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
Path(cfg.VECTORSTORE_DIR).mkdir(parents=True, exist_ok=True)
init_db()

origins = [o.strip() for o in cfg.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(graph.router, prefix="/api/v1")
app.include_router(rca.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "vjbrain-api", "version": "2.0.0"}
