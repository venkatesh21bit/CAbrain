"""
VJbrain API — Universal Document Ingestion & Knowledge Graph Agent
FastAPI application entry point.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import get_settings
from .api.v1 import documents, chat, graph

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

cfg = get_settings()

app = FastAPI(
    title="VJbrain Knowledge API",
    description="Universal Document Ingestion & Knowledge Graph Agent for industrial plant documentation.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Ensure storage directories exist at startup
Path(cfg.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
Path(cfg.VECTORSTORE_DIR).mkdir(parents=True, exist_ok=True)

# CORS
origins = [o.strip() for o in cfg.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(documents.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(graph.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "vjbrain-api"}
