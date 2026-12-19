"""Product Matching & RAG Agent — retrieve datasheet-backed candidates."""

from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from app.models.schemas import ProductMatch, StructuredRequirements
from app.services.rag import RAGService


class ProductMatchingAgent(BaseAgent):
    name = "product_matching"
    system_prompt = """You rank industrial instrumentation products for a distributor RFQ.
Given requirements and RAG excerpts, explain fit briefly. Prefer exact range/area matches."""

    def __init__(self, settings, llm=None, rag: RAGService | None = None):
        super().__init__(settings, llm)
        self.rag = rag or RAGService(settings)

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        req: StructuredRequirements = context["structured_requirements"]
        original = context["requirements_text"]

        # Build search query from structured + original text + ontology physics expansion
        query_parts = [original]
        query_parts.extend(req.instrument_types)
        query_parts.extend(req.measurement_parameters)
        expanded_terms: list[str] = context.get("expanded_rag_terms", [])
        if expanded_terms:
            query_parts.extend(expanded_terms)
        query = " ".join(query_parts)

        if self.rag.index_is_stale():
            self.rag.build_index(force=True)
        elif not self.rag._chunks:
            self.rag.build_index(force=False)

        matches: list[ProductMatch] = self.rag.search(query)
        rag_context = self.rag.format_context_for_llm(matches)
        chunk_count = len(self.rag._chunks)

        # Keep matching deterministic and fast. Downstream proposal/design agents
        # receive rag_context and can use Grok once, instead of adding another
        # blocking LLM call here.
        ranking_note = "\n".join(
            f"- {m.product_code}: {m.title} ({m.source_file})"
            for m in matches[:3]
        )

        return {
            "matched_products": matches,
            "rag_context": rag_context,
            "metadata": {
                **context.get("metadata", {}),
                "rag_ranking_note": ranking_note,
                "rag_chunk_count": chunk_count,
                "rag_index_stale": False,
            },
        }
