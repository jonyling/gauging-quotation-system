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
from app.services.pricing import PricingService
from app.services.rag import RAGService

logger = logging.getLogger(__name__)


class QuoteOrchestrator:
    """
    End-to-end flow:
      intake → RAG match → pricing → solution design → proposal draft [→ PDF]
    """

    def __init__(self, settings: Settings | None = None):
        from app.core.config import get_settings

        self.settings = settings or get_settings()
        self.llm = GrokClient(self.settings)
        self.rag = RAGService(self.settings)
        self.pricing = PricingService(self.settings)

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
            "metadata": {"engine": "hermes" if self.settings.hermes_enabled else "sequential"},
        }

        for agent in (
            self.intake,
            self.matching,
            self.pricing_agent,
            self.design,
            self.proposal,
        ):
            logger.info("Running agent: %s", agent.name)
            updates = agent.run(context)
            context.update(updates)

        pdf_path = None
        response = DraftQuoteResponse(
            structured_requirements=context["structured_requirements"],
            matched_products=context.get("matched_products", []),
            line_items=context.get("line_items", []),
            solution_summary=context.get("solution_summary", ""),
            proposal_draft=context.get("proposal_draft", ""),
            subtotal=context.get("subtotal"),
            currency=context.get("currency", "SGD"),
            pdf_path=None,
            metadata=context.get("metadata", {}),
        )

        if request.generate_pdf:
            from app.services.pdf_proposal import generate_proposal_pdf

            path = generate_proposal_pdf(
                self.settings,
                response,
                request.customer_name,
                request.project_name,
            )
            pdf_path = str(path)
            response.pdf_path = pdf_path

        return response
