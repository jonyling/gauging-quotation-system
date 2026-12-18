"""Orchestrates the multi-agent quote pipeline (Hermes or sequential fallback)."""

from __future__ import annotations

import logging
from typing import Any

from agents.pricing_agent import PricingAgent
from agents.product_matching import ProductMatchingAgent
from agents.proposal_generator import ProposalGeneratorAgent
from agents.requirements_intake import RequirementsIntakeAgent
from agents.solution_design import SolutionDesignAgent
from app.core.config import Settings
from app.models.schemas import DraftQuoteResponse, QuoteRequest
from app.services.llm import GrokClient
from app.services.ontology_engine import OntologyEngine
from app.services.pricing import PricingService
from app.services.rag import RAGService

logger = logging.getLogger(__name__)


class QuoteOrchestrator:
    """
    End-to-end SI-OS Ontology-governed quote flow:
      intake → RAG match → local pricing (Tier 2/3)
      → Ontology governance & Tier-1 sanitization barrier
      → solution design (Tier 1 only) → proposal draft (Tier 1 only) [→ PDF]
    """

    def __init__(
        self,
        settings: Settings | None = None,
        llm: GrokClient | None = None,
        rag: RAGService | None = None,
        pricing: PricingService | None = None,
        ontology: OntologyEngine | None = None,
    ):
        from app.core.config import get_settings

        self.settings = settings or get_settings()
        self.llm = llm or GrokClient(self.settings)
        self.rag = rag or RAGService(self.settings)
        self.pricing = pricing or PricingService(self.settings)
        self.ontology = ontology or OntologyEngine(self.settings.ontology_dir)

        self.intake = RequirementsIntakeAgent(self.settings, self.llm)
        self.matching = ProductMatchingAgent(self.settings, self.llm, self.rag)
        self.pricing_agent = PricingAgent(self.settings, self.llm, self.pricing)
        self.design = SolutionDesignAgent(self.settings, self.llm)
        self.proposal = ProposalGeneratorAgent(self.settings, self.llm)

    def run(self, request: QuoteRequest) -> DraftQuoteResponse:
        context: dict[str, Any] = {
            "requirements_text": request.requirements_text,
            "quantity_hint": request.quantity_hint,
            "customer_name": request.customer_name,
            "project_name": request.project_name,
            "include_pricing": request.include_pricing,
            "is_special_project_discount": request.is_special_project_discount,
            "metadata": {"engine": "hermes" if self.settings.hermes_enabled else "sequential"},
        }

        # Phase A1: Intake & RAG product retrieval
        for agent in (self.intake, self.matching):
            logger.info("Running agent: %s", agent.name)
            updates = agent.run(context)
            context.update(updates)

        # Phase A2: Pre-Pricing Physics Quarantine (remove physically invalid SKUs before costing!)
        raw_matches = context.get("matched_products", [])
        surviving_matches, excluded_matches, physics_alerts, cross_principal_note = (
            self.ontology.quarantine_physics_excluded_matches(
                request.requirements_text, raw_matches
            )
        )
        context["matched_products"] = surviving_matches
        if excluded_matches:
            context["rag_context"] = self.rag.format_context_for_llm(surviving_matches)

        # Phase A3: Deterministic local pricing (only on surviving, physically valid SKUs)
        logger.info("Running agent: %s", self.pricing_agent.name)
        context.update(self.pricing_agent.run(context))

        # Phase B: Deterministic SI-OS Ontology evaluation (routing, gates, catalog gap, cross-sell)
        internal_costing: dict[str, Any] = context.get("internal_costing", {})
        governance_report = self.ontology.evaluate_governance(
            request=request,
            structured_req=context["structured_requirements"],
            matched_products=surviving_matches,
            internal_costing=internal_costing,
            excluded_products=excluded_matches,
            precomputed_physics=(physics_alerts, cross_principal_note),
        )
        ontology_guidance = self.ontology.format_tier1_guidance_for_agents(governance_report)

        # Phase C: HARD TIER 2/3 DATA ISOLATION BARRIER before external LLM agents
        llm_safe_context = self.ontology.sanitize_context_for_llm(context)
        llm_safe_context["ontology_guidance"] = ontology_guidance

        for agent in (self.design, self.proposal):
            logger.info("Running LLM-isolated agent: %s", agent.name)
            updates = agent.run(llm_safe_context)
            llm_safe_context.update(updates)
            context[agent.name] = updates

        # Re-attach internal-only costing metrics to response metadata ONLY if NOT Tier 3 restricted
        response_metadata = {
            **context.get("metadata", {}),
            "routing_department": governance_report.routing_department,
            "required_gp_floor_pct": governance_report.required_gp_floor_pct,
            "release_blocked": governance_report.release_blocked,
            "llm_cost_isolation_enforced": True,
        }
        if governance_report.data_tier != "Tier_3_Restricted_Executive":
            if internal_costing.get("quote_gross_margin_pct") is not None:
                response_metadata["quote_gross_margin_pct"] = internal_costing[
                    "quote_gross_margin_pct"
                ]

        response = DraftQuoteResponse(
            structured_requirements=context["structured_requirements"],
            matched_products=context.get("matched_products", []),
            line_items=context.get("line_items", []),
            solution_summary=llm_safe_context.get("solution_summary", ""),
            proposal_draft=llm_safe_context.get("proposal_draft", ""),
            subtotal=context.get("subtotal"),
            currency=context.get("currency", "SGD"),
            pdf_path=None,
            governance_report=governance_report,
            metadata=response_metadata,
        )

        if request.generate_pdf:
            from app.services.pdf_proposal import generate_proposal_pdf

            path = generate_proposal_pdf(
                self.settings,
                response,
                request.customer_name,
                request.project_name,
            )
            response.pdf_path = str(path)

        return response
