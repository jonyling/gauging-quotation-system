"""Pricing Agent — apply distributor price lists to matched products."""

from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from app.models.schemas import ProductMatch, QuoteLineItem, StructuredRequirements
from app.services.pricing import PricingService


class PricingAgent(BaseAgent):
    name = "pricing"
    system_prompt = """You assist with industrial product pricing. When prices are missing,
suggest list-price placeholders and note that final pricing requires confirmation."""

    def __init__(self, settings, llm=None, pricing: PricingService | None = None):
        super().__init__(settings, llm)
        self.pricing = pricing or PricingService(settings)

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        if not context.get("include_pricing", True):
            return {"line_items": [], "subtotal": None}

        req: StructuredRequirements = context["structured_requirements"]
        matches: list[ProductMatch] = context.get("matched_products", [])
        codes = [m.product_code for m in matches]
        descriptions = {m.product_code: m.title for m in matches}

        line_items: list[QuoteLineItem] = self.pricing.build_line_items(
            codes,
            descriptions,
            quantity=req.quantity,
        )

        # Fill missing prices with placeholder for draft quotes
        for item in line_items:
            if item.unit_price is None:
                item.unit_price = None  # TBD in UI
                item.line_total = None

        subtotal = sum(
            (li.line_total or 0) for li in line_items if li.line_total is not None
        )
        subtotal = subtotal if subtotal > 0 else None
        total_cost = sum(
            (li.cost_price or 0) * li.quantity
            for li in line_items
            if li.cost_price is not None
        )
        total_list = sum(
            (li.list_price or 0) * li.quantity
            for li in line_items
            if li.list_price is not None
        )
        quote_margin_pct = None
        if subtotal and total_cost and subtotal > 0:
            quote_margin_pct = round((subtotal - total_cost) / subtotal * 100, 2)

        pricing_note = (
            "Pseudo pricing uses generated list prices; final distributor cost, "
            "discounts, lead time, and validity must be confirmed."
        )
        is_special = bool(context.get("is_special_project_discount", False))
        data_tier = (
            "Tier_3_Restricted_Executive" if is_special else "Tier_2_Internal_Operational"
        )

        # Keep Tier 2/3 cost & margin calculations isolated in `internal_costing`
        # so Orchestrator can strip them before calling downstream LLM agents.
        internal_costing = {
            "data_tier": data_tier,
            "is_special_project_discount": is_special,
            "quote_subtotal_sell": subtotal,
            "quote_total_cost": total_cost if total_cost > 0 else None,
            "quote_total_list": total_list if total_list > 0 else None,
            "quote_gross_margin_pct": quote_margin_pct,
            "pricing_model": "list - discount% = cost; cost + markup% = sell (local deterministic)",
        }

        return {
            "line_items": line_items,
            "subtotal": subtotal,
            "currency": line_items[0].currency if line_items else "SGD",
            "internal_costing": internal_costing,
            "metadata": {
                **context.get("metadata", {}),
                "pricing_note": pricing_note,
                "pricing_data_tier": data_tier,
            },
        }
