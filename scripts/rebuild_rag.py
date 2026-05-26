"""Rebuild RAG vector index from data/datasheets/ (run after harvest)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from app.core.config import get_settings
from app.services.rag import RAGService

if __name__ == "__main__":
    s = get_settings()
    rag = RAGService(s)
    files = rag.list_datasheet_files()
    print(f"Indexing {len(files)} datasheet files...")
    n = rag.build_index(force=True)
    print(f"Done: {n} chunks -> {s.vector_store_dir / 'index.json'}")
