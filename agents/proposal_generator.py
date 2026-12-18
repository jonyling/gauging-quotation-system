"""Proposal Generator Agent — customer-facing draft narrative."""

from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from app.models.schemas import QuoteLineItem, StructuredRequirements


class ProposalGeneratorAgent(BaseAgent):
    name = "proposal_generator"
    system_prompt = """You write professional B2B proposals for Gauging & Automation Pte Ltd,
a Singapore distributor of Rosemount, Siemens, Cameron, Precision Digital, and related brands.
Tone: clear, technical, courteous. Include scope, deliverables, and exclusions."""

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        req: StructuredRequirements = context["structured_requirements"]
        customer = context.get("customer_name", "Customer")
        project = context.get("project_name", "Project")
        solution = context.get("solution_summary", "")
        line_items: list[QuoteLineItem] = context.get("line_items", [])

        pricing_table = "\n".join(
            f"| {li.product_code} | {li.description[:40]} | {li.quantity} | "
            f"{li.unit_price or 'TBD'} |"
            for li in line_items
        )

        rag_context = context.get("rag_context", "")
        ontology_guidance = context.get("ontology_guidance", "")

        if self.llm.available:
            draft = self._llm_text(
                f"Customer: {customer}\nProject: {project}\n\n"
                f"Requirements summary:\n{req.raw_summary}\n\n"
                f"Solution design:\n{solution}\n\n"
                f"SI-OS Outcome & Cross-Sell Context (Tier 1 customer-safe only):\n"
                f"{ontology_guidance or 'None'}\n\n"
                f"Datasheet evidence (use for technical accuracy):\n{rag_context}\n\n"
                f"Customer sell pricing lines (NEVER include internal cost/margin):\n{pricing_table}\n\n"
                "Write a 2-3 paragraph proposal draft with numbered deliverables, clear "
                "technical clarification points where specs are unconfirmed, and optional "
                "value-add audit/commissioning/AMC scope where relevant."
            )
        else:
            draft = (
                f"Dear {customer},\n\n"
                f"Thank you for the opportunity to quote on **{project}**.\n\n"
                f"Gauging & Automation Pte Ltd proposes the engineered instrumentation "
                f"and compliance-backed solution summarized below. Leveraging our local "
                f"engineering, BCA project execution, and field verification capabilities "
                f"in Singapore, we focus on safe, accurate, fit-for-purpose measurement.\n\n"
                f"{solution[:1000]}\n\n"
                f"Commercial figures are indicative where marked TBD; final pricing and "
                f"technical sizing remain subject to confirmation of unverified process "
                f"parameters and internal approval.\n\n"
                f"Regards,\n{self.settings.company_name}"
            )

        return {"proposal_draft": draft.strip()}
