import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings
from app.services.rag import RAGService

s = get_settings()
rag = RAGService(s)
files = rag.list_datasheet_files()
print("datasheet files:", len(files))
idx = s.vector_store_dir / "index.json"
print("index exists:", idx.exists())
if idx.exists():
    import json
    data = json.loads(idx.read_text(encoding="utf-8"))
    print("cached chunks:", len(data.get("chunks", [])))
print("rebuilding...")
n = rag.build_index(force=True)
print("chunks:", n)
for m in rag.search("pressure transmitter 4-20mA Zone 2", top_k=5):
    print(m.product_code, m.relevance_score, m.source_file[:50])
