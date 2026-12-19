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
                f"Thank you for the opportunity to submit our technical and commercial proposal for **{project}**.\n\n"
                f"Gauging & Automation Pte Ltd proposes the engineered instrumentation solution "
                f"outlined below, supported by our local Singapore engineering, BCA project execution, "
                f"and field verification capabilities.\n\n"
                f"{solution}\n\n"
                f"## Commercial Notes & Validity\n"
                f"- Commercial figures are indicative where marked TBD; final pricing and technical "
                f"sizing remain subject to confirmation of the open process parameters listed above.\n"
                f"- Standard G&A engineering sizing is included in our scope; where novel fluid "
                f"properties or updated industry standards apply, principal confirmation will be "
                f"completed prior to binding order execution.\n\n"
                f"Regards,\n{self.settings.company_name}"
            )

        return {"proposal_draft": draft.strip()}
