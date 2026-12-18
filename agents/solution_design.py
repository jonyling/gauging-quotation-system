"""Solution Design Agent — BOM narrative and integration notes."""

from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from app.models.schemas import ProductMatch, StructuredRequirements


class SolutionDesignAgent(BaseAgent):
    name = "solution_design"
    system_prompt = """You design process automation solutions for Singapore oil & gas,
marine, and industrial plants. Summarize architecture, BOM, and compliance considerations."""

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        req: StructuredRequirements = context["structured_requirements"]
        matches: list[ProductMatch] = context.get("matched_products", [])

        bom_lines = [
            f"- {m.product_code}: {m.title} (source: {m.source_file})" for m in matches
        ]
        bom_text = "\n".join(bom_lines) if bom_lines else "- No products matched yet"

        rag_context = context.get("rag_context", "")
        ontology_guidance = context.get("ontology_guidance", "")

        if self.llm.available:
            summary = self._llm_text(
                f"Customer requirements:\n{req.raw_summary}\n\n"
                f"Instrument types: {req.instrument_types}\n"
                f"Hazardous area: {req.hazardous_area}\n"
                f"Quantity: {req.quantity}\n\n"
                f"SI-OS Ontology Guidance (MUST obey physics guardrails & clarifications):\n"
                f"{ontology_guidance or 'None'}\n\n"
                f"Proposed BOM:\n{bom_text}\n\n"
                f"Datasheet evidence (RAG — cite specs only from this):\n{rag_context}\n\n"
                "Write a concise solution design (bullet points): scope, engineering physics "
                "considerations, required clarifications (do not over-specify blindly), "
                "recommended options, and applicable cross-sell/upsell scope."
            )
        else:
            guidance_block = (
                f"\n\n## SI-OS Ontology Guidance & Guardrails\n{ontology_guidance}"
                if ontology_guidance
                else ""
            )
            summary = (
                f"## Solution scope\n{req.raw_summary[:500]}\n\n"
                f"## Recommended BOM\n{bom_text}\n\n"
                f"## Assumptions\n"
                f"- Quantity: {req.quantity}\n"
                f"- Area classification: {req.hazardous_area or 'To be confirmed'}\n"
                f"- Configure XAI_API_KEY for AI-generated design notes."
                f"{guidance_block}"
            )

        return {"solution_summary": summary.strip()}
