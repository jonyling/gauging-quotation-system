"""RAG over product datasheets — local embeddings + vector store on disk."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app.core.config import Settings
from app.models.schemas import ProductMatch

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf"}


class RAGService:
    """Index and search datasheet text under data/datasheets/."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.datasheets_dir = Path(settings.datasheets_dir)
        self.store_dir = Path(settings.vector_store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self._index_path = self.store_dir / "index.json"
        self._metadata_path = self.store_dir / "metadata.json"
        self._embeddings: np.ndarray | None = None
        self._chunks: list[dict] = []
        self._model = None

    def _load_embedder(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.settings.embedding_model)
        return self._model

    def _read_file(self, path: Path) -> str:
        if path.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader

                reader = PdfReader(str(path))
                return "\n".join(page.extract_text() or "" for page in reader.pages)
            except Exception as exc:
                logger.warning("PDF read failed %s: %s", path, exc)
                return ""
        return path.read_text(encoding="utf-8", errors="ignore")

    def _chunk_text(self, text: str, source: str, product_code: str) -> list[dict]:
        """Split text into overlapping chunks for retrieval."""
        text = re.sub(r"\n{3,}", "\n\n", text.strip())
        if not text:
            return []

        # Infer product code from filename if not in body
        if not product_code:
            stem = Path(source).stem
            product_code = stem.split("_")[0] if "_" in stem else stem

        chunk_size = 600
        overlap = 120
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk = text[start:end]
            chunks.append(
                {
                    "text": chunk,
                    "source": source,
                    "product_code": product_code,
                    "title": Path(source).stem.replace("_", " "),
                }
            )
            if end >= len(text):
                break
            start = end - overlap
        return chunks

    def _guess_product_code(self, filename: str) -> str:
        """Extract model code from filename (SUP-P300, PD8-6000, PD6928, GS8532-EX, etc.)."""
        base = Path(filename).stem
        # Strip leading timestamp prefix from GA attachment_files downloads
        base = re.sub(r"^\d{10,}_", "", base)
        patterns = [
            r"(SUP-[A-Z0-9-]+)",
            r"(PD\d-\d{3,4}[A-Z0-9]*)",
            r"(PD\d{3,4}[A-Z0-9-]*)",
            r"(SITRANS-[A-Z0-9\s-]+)",
            r"(GS\d{4}-?EX)",
            r"(CZLB[A-Z0-9-]*)",
            r"(IDOIL-[A-Z0-9]+)",
            r"(IDSET-[A-Z0-9]+)",
            r"(LABCOM[\s_-]?\d{3})",
            r"([A-Z]{2,6}-\d[A-Z0-9]{1,7})",
        ]
        upper = base.upper()
        for pat in patterns:
            m = re.search(pat, upper, re.I)
            if m:
                return re.sub(r"\s+", "-", m.group(1).strip())[:40]
        return base[:48]

    _NON_PRODUCT_MARKERS: tuple[str, ...] = (
        "00_INDEX",
        "INDEX_",
        "API 2350",
        "API_2350",
        "DECLARATION-OF-CONFORMITY",
        "DECLARATION_OF_CONFORMITY",
        "ATEX CERTIFICATE",
        "WIRING_DIAGRAMS",
        "WIRING DIAGRAMS",
        "BROCHURE",
        "COMPARISON",
        "BOOSTING EFFICIENCY",
        "MEASURE FLOW RATE WITH LEVEL SENSORS",
        "ENGINEER'S GUIDE",
        "APPLICATION NOTE",
    )

    def _is_product_datasheet(self, path: Path) -> bool:
        """Skip index files, standards guides, certificates, and app notes."""
        name = path.stem.upper()
        if any(marker in name for marker in self._NON_PRODUCT_MARKERS):
            return False
        return True

    def list_datasheet_files(self) -> list[Path]:
        if not self.datasheets_dir.exists():
            return []
        files = []
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(self.datasheets_dir.rglob(f"*{ext}"))
        filtered = [
            p
            for p in files
            if self._is_product_datasheet(p)
            and "downloaded_pdf" not in p.parts
        ]

        # Keep PDFs in the canonical folder for audit/reference, but avoid
        # indexing a PDF when its extracted .txt/.md companion is available.
        by_stem: dict[str, Path] = {}
        priority = {".txt": 0, ".md": 1, ".pdf": 2}
        for path in sorted(filtered):
            key = path.stem.lower()
            existing = by_stem.get(key)
            if existing is None or priority.get(path.suffix.lower(), 9) < priority.get(
                existing.suffix.lower(), 9
            ):
                by_stem[key] = path

        return sorted(by_stem.values())

    def index_is_stale(self) -> bool:
        """True when datasheets changed since index.json was written."""
        files = self.list_datasheet_files()
        if not files:
            return bool(self._index_path.exists())
        if not self._index_path.exists():
            return True
        index_mtime = self._index_path.stat().st_mtime
        newest = max(p.stat().st_mtime for p in files)
        return newest > index_mtime

    def build_index(self, force: bool = False) -> int:
        """Embed all datasheets; persist index to data/vector_store/."""
        files = self.list_datasheet_files()
        if not files:
            logger.info("No datasheets found in %s", self.datasheets_dir)
            self._chunks = []
            self._embeddings = None
            return 0

        if not force and self._index_path.exists() and not self.index_is_stale():
            self._load_index()
            if self._chunks:
                return len(self._chunks)
        if self.index_is_stale():
            logger.info("RAG index stale — rebuilding from datasheets")

        try:
            model = self._load_embedder()
        except (ImportError, OSError) as exc:
            logger.warning("Embedder unavailable (%s); falling back to keyword search.", exc)
            self._chunks = []
            self._embeddings = None
            return 0

        all_chunks: list[dict] = []
        min_chars = 80
        for path in files:
            text = self._read_file(path)
            if len(text.strip()) < min_chars:
                logger.debug("Skip short/empty: %s", path.name)
                continue
            code = self._guess_product_code(path.name)
            rel = str(path.relative_to(self.datasheets_dir))
            all_chunks.extend(self._chunk_text(text, rel, code))

        if not all_chunks:
            return 0

        texts = [c["text"] for c in all_chunks]
        embeddings = model.encode(texts, show_progress_bar=False)

        self._chunks = all_chunks
        self._embeddings = np.array(embeddings, dtype=np.float32)

        payload = {
            "chunks": all_chunks,
            "embeddings": self._embeddings.tolist(),
        }
        self._index_path.write_text(json.dumps(payload), encoding="utf-8")
        self._write_metadata(len(files), len(all_chunks))
        return len(all_chunks)

    def _write_metadata(self, datasheet_count: int, chunk_count: int) -> None:
        metadata = {
            "datasheet_count": datasheet_count,
            "chunk_count": chunk_count,
            "built_at": datetime.now(timezone.utc).isoformat(),
        }
        self._metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    def get_index_metadata(self) -> dict:
        """Read lightweight RAG metadata without loading the vector index."""
        if not self._metadata_path.exists():
            return {}
        try:
            return json.loads(self._metadata_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Could not load vector metadata: %s", exc)
            return {}

    def _load_index(self) -> None:
        if not self._index_path.exists():
            return
        try:
            data = json.loads(self._index_path.read_text(encoding="utf-8"))
            self._chunks = data.get("chunks", [])
            emb = data.get("embeddings")
            self._embeddings = np.array(emb, dtype=np.float32) if emb else None
        except Exception as exc:
            logger.warning("Could not load vector index: %s", exc)

    def search(self, query: str, top_k: int | None = None) -> list[ProductMatch]:
        """Semantic search; falls back to keyword overlap if index empty."""
        top_k = top_k or self.settings.rag_top_k
        if not self._chunks:
            self.build_index()

        if not self._chunks or self._embeddings is None or len(self._embeddings) == 0:
            return self._keyword_fallback(query, top_k)

        try:
            model = self._load_embedder()
        except (ImportError, OSError) as exc:
            logger.warning("Embedder unavailable during search (%s); using keyword fallback.", exc)
            return self._keyword_fallback(query, top_k)

        q_emb = model.encode([query], show_progress_bar=False)[0]
        q_norm = np.linalg.norm(q_emb) + 1e-9
        scores = (self._embeddings @ q_emb) / (
            np.linalg.norm(self._embeddings, axis=1) * q_norm + 1e-9
        )

        # Best chunk per source file (avoid collapsing unlike products with weak codes)
        best_by_source: dict[str, tuple[int, float]] = {}
        for idx, score in enumerate(scores):
            source = self._chunks[idx]["source"]
            if source not in best_by_source or score > best_by_source[source][1]:
                best_by_source[source] = (idx, float(score))

        ranked = sorted(best_by_source.values(), key=lambda x: x[1], reverse=True)[:top_k]
        results = []
        for idx, score in ranked:
            c = self._chunks[idx]
            results.append(
                ProductMatch(
                    product_code=c["product_code"],
                    title=c["title"],
                    relevance_score=round(score, 4),
                    excerpt=c["text"][:900].replace("\n", " "),
                    source_file=c["source"],
                )
            )
        return results

    _STOPWORDS: frozenset[str] = frozenset(
        {
            "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
            "have", "has", "had", "not", "but", "what", "which", "there", "their", "they",
            "would", "could", "should", "will", "just", "only", "also", "very", "more",
            "some", "into", "over", "under", "about", "after", "before", "been", "being",
            "than", "then", "them", "these", "those", "such", "each", "other", "new",
            "project", "requirement", "requirements", "technical", "details", "confirmed",
            "yet", "things", "know", "might", "rather", "located", "please", "quote",
            "need", "needs", "system", "product", "customer", "station", "island",
            "google", "jurong", "singapore", "pte", "ltd",
        }
    )

    @staticmethod
    def _infer_brand(path: Path) -> str:
        """Infer principal brand from datasheet path/filename for cross-principal checks."""
        joined = str(path).lower()
        brand_map = (
            ("boppreuther", "Bopp & Reuther"),
            ("bopp", "Bopp & Reuther"),
            ("sitrans", "Siemens"),
            ("siemens", "Siemens"),
            ("sipart", "Siemens"),
            ("rosemount", "Emerson Rosemount"),
            ("emerson", "Emerson Rosemount"),
            ("contrec", "Contrec"),
            ("berthold", "Berthold"),
            ("fluidwell", "Fluidwell"),
            ("hitrol", "Hitrol"),
            ("sup-", "Supmea"),
            ("supmea", "Supmea"),
            ("noshok", "Noshok"),
            ("pd6", "Precision Digital"),
            ("pd7", "Precision Digital"),
            ("pd8", "Precision Digital"),
            ("pd9", "Precision Digital"),
            ("protex", "Precision Digital"),
            ("cs_instruments", "CS Instruments"),
            ("dp500", "CS Instruments"),
        )
        for token, brand in brand_map:
            if token in joined:
                return brand
        return ""

    def _keyword_fallback(self, query: str, top_k: int) -> list[ProductMatch]:
        """Fast stopword-filtered, title-boosted keyword search using cached word sets."""
        raw_terms = re.findall(r"[a-z0-9]{3,}", query.lower())
        query_terms = {t for t in raw_terms if t not in self._STOPWORDS}
        if not query_terms:
            return []

        if not hasattr(self, "_keyword_cache"):
            self._keyword_cache: list[tuple[Path, str, set[str], str]] = []
            for path in self.list_datasheet_files():
                # Skip unextracted binary PDFs during live keyword fallback to avoid multi-minute pypdf stalls
                if path.suffix.lower() == ".pdf":
                    continue
                raw_text = path.read_text(encoding="utf-8", errors="ignore")
                if len(raw_text.strip()) < 40:
                    continue
                words = set(re.findall(r"[a-z0-9]{3,}", raw_text.lower()))
                excerpt = raw_text[:400].replace("\n", " ")
                self._keyword_cache.append((path, path.stem.lower(), words, excerpt))

        scored: list[tuple[float, Path, str]] = []
        denom = max(len(query_terms), 1)
        for path, title_lower, doc_words, excerpt in self._keyword_cache:
            title_hits = sum(1 for t in query_terms if t in title_lower)
            body_hits = len(query_terms & doc_words)
            if body_hits == 0 and title_hits == 0:
                continue
            # Require at least 2 domain-term hits (or a direct title match) to avoid random manuals
            if title_hits == 0 and body_hits < 2:
                continue
            weighted = (body_hits + 3.0 * title_hits) / (denom + 3.0)
            scored.append((min(weighted, 1.0), path, excerpt))

        scored.sort(key=lambda x: x[0], reverse=True)
        out = []
        for score, path, excerpt in scored[:top_k]:
            rel = str(path.relative_to(self.datasheets_dir))
            code = self._guess_product_code(path.name)
            out.append(
                ProductMatch(
                    product_code=code,
                    title=path.stem.replace("_", " "),
                    brand=self._infer_brand(path),
                    relevance_score=round(score, 4),
                    excerpt=excerpt,
                    source_file=rel,
                )
            )
        return out

    def format_context_for_llm(self, matches: list[ProductMatch], max_chars: int = 6000) -> str:
        """Build datasheet-grounded context block for downstream agents."""
        parts = []
        for m in matches:
            parts.append(
                f"### {m.product_code} — {m.title}\n"
                f"Source: {m.source_file} (relevance {m.relevance_score})\n"
                f"{m.excerpt}\n"
            )
        text = "\n".join(parts)
        return text[:max_chars]
