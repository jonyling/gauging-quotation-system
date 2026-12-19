"""
FastAPI application entry point.

Run with:
  uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import datasheets, quote
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Gauging SI-OS API",
    description="Gauging & Automation — SI-OS ontology-governed multi-agent quotation backend",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(quote.router)
app.include_router(datasheets.router)


@app.on_event("startup")
def startup_index_datasheets():
    """Warm RAG index on startup if datasheets exist."""
    from app.services.rag import RAGService

    rag = RAGService(settings)
    if rag.list_datasheet_files():
        rag.build_index()


@app.get("/")
def root():
    return {
        "service": "Gauging SI-OS",
        "docs": "/docs",
        "health": "/api/health",
    }
