"""Orchestrates the multi-agent quote pipeline (Hermes or sequential fallback)."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from agents.pricing_agent import PricingAgent
from agents.product_matching import ProductMatchingAgent
from agents.proposal_generator import ProposalGeneratorAgent
from agents.requirements_intake import RequirementsIntakeAgent
from agents.solution_design import SolutionDesignAgent
from app.core.config import Settings
from app.models.schemas import DraftQuoteResponse, QuoteRequest
from app.services.audit_log import AuditLogService
from app.services.llm import GrokClient
from app.services.ontology_engine import OntologyEngine
from app.services.pricing import PricingService
from app.services.rag import RAGService
from app.services.verification import VerificationService

logger = logging.getLogger(__name__)


class QuoteOrchestrator:
    """
    End-to-end SI-OS Ontology-governed quote flow:
      intake → pre-RAG physics query expansion → RAG match
      → physics quarantine → local pricing (Tier 2/3)
      → Ontology governance & Tier-1 sanitization barrier
      → solution design (Tier 1 only) → proposal draft (Tier 1 only)
      → VER-01..VER-05 verification scorecard → dual PDFs → audit log
    """

    def __init__(
        self,
        settings: Settings | None = None,
        llm: GrokClient | None = None,
        rag: RAGService | None = None,
        pricing: PricingService | None = None,
        ontology: OntologyEngine | None = None,
        verifier: VerificationService | None = None,
        audit_log: AuditLogService | None = None,
        enable_audit_log: bool = True,
    ):
        from app.core.config import get_settings

        self.settings = settings or get_settings()
        self.llm = llm or GrokClient(self.settings)
        self.rag = rag or RAGService(self.settings)
        self.pricing = pricing or PricingService(self.settings)
        self.ontology = ontology or OntologyEngine(self.settings.ontology_dir)
        self.verifier = verifier or VerificationService()
        self.audit_log = audit_log or (AuditLogService() if enable_audit_log else None)

        self.intake = RequirementsIntakeAgent(self.settings, self.llm)
        self.matching = ProductMatchingAgent(self.settings, self.llm, self.rag)
        self.pricing_agent = PricingAgent(self.settings, self.llm, self.pricing)
        self.design = SolutionDesignAgent(self.settings, self.llm)
        self.proposal = ProposalGeneratorAgent(self.settings, self.llm)

    @staticmethod
    def _new_quote_id() -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        token = uuid.uuid4().hex[:6].upper()
        return f"GA-SIOS-{stamp}-{token}"

    def run(self, request: QuoteRequest) -> DraftQuoteResponse:
        quote_id = self._new_quote_id()
        context: dict[str, Any] = {
            "quote_id": quote_id,
            "requirements_text": request.requirements_text,
            "quantity_hint": request.quantity_hint,
            "customer_name": request.customer_name,
            "project_name": request.project_name,
            "include_pricing": request.include_pricing,
            "is_special_project_discount": request.is_special_project_discount,
            "metadata": {"engine": "hermes" if self.settings.hermes_enabled else "sequential"},
        }

        # Phase A0: Intake (redact any internal margin/discount notes BEFORE calling LLM intake!)
        logger.info("Running agent: %s", self.intake.name)
        intake_context = {
            **context,
            "requirements_text": self.ontology.redact_internal_commercial_text(
                request.requirements_text
            ),
        }
        context.update(self.intake.run(intake_context))

        # Phase A1: Pre-RAG Physics & System-Component Query Expansion → RAG retrieval
        expanded_rag_terms = self.ontology.expand_rag_query(
            request, context["structured_requirements"]
        )
        context["expanded_rag_terms"] = expanded_rag_terms
        if expanded_rag_terms:
            logger.info("Pre-RAG physics expansion terms: %s", expanded_rag_terms)

        logger.info("Running agent: %s", self.matching.name)
        context.update(self.matching.run(context))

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

        # Phase B: Deterministic SI-OS Ontology evaluation (routing, gates, sizing, co-funding, cross-sell)
        internal_costing: dict[str, Any] = context.get("internal_costing", {})
        governance_report = self.ontology.evaluate_governance(
            request=request,
            structured_req=context["structured_requirements"],
            matched_products=surviving_matches,
            internal_costing=internal_costing,
            excluded_products=excluded_matches,
            precomputed_physics=(physics_alerts, cross_principal_note),
            expanded_rag_terms=expanded_rag_terms,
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
            "quote_id": quote_id,
            "routing_department": governance_report.routing_department,
            "required_gp_floor_pct": governance_report.required_gp_floor_pct,
            "sizing_authority": governance_report.sizing_authority,
            "release_blocked": governance_report.release_blocked,
            "llm_cost_isolation_enforced": True,
        }
        if governance_report.data_tier != "Tier_3_Restricted_Executive":
            if internal_costing.get("quote_gross_margin_pct") is not None:
                response_metadata["quote_gross_margin_pct"] = internal_costing[
                    "quote_gross_margin_pct"
                ]

        response = DraftQuoteResponse(
            quote_id=quote_id,
            structured_requirements=context["structured_requirements"],
            matched_products=context.get("matched_products", []),
            line_items=context.get("line_items", []),
            solution_summary=llm_safe_context.get("solution_summary", ""),
            proposal_draft=llm_safe_context.get("proposal_draft", ""),
            subtotal=context.get("subtotal"),
            currency=context.get("currency", "SGD"),
            pdf_path=None,
            internal_review_pdf_path=None,
            governance_report=governance_report,
            verification_scorecard=None,
            metadata=response_metadata,
        )

        # Phase D: Automated VER-01..VER-05 Verification Scorecard
        response.verification_scorecard = self.verifier.evaluate(
            response=response,
            request=request,
            internal_costing=internal_costing,
        )

        # Phase E: Generate clean Customer-Ready Draft PDF + separate Internal Review Sheet PDF
        if request.generate_pdf:
            from app.services.pdf_proposal import (
                generate_internal_review_pdf,
                generate_proposal_pdf,
            )

            customer_pdf = generate_proposal_pdf(
                self.settings,
                response,
                request.customer_name,
                request.project_name,
            )
            internal_pdf = generate_internal_review_pdf(
                self.settings,
                response,
                request.customer_name,
                request.project_name,
            )
            response.pdf_path = str(customer_pdf)
            response.internal_review_pdf_path = str(internal_pdf)

        # Phase F: Append Tier-safe audit row to persistent CSV audit log
        if self.audit_log is not None:
            self.audit_log.log_quote_run(request, response)

        return response
