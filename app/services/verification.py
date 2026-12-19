"""Executable Day 3 Verification Scorecard (VER-01..VER-05) for SI-OS quotes.

Implements materiality-first automated eval-audit checks directly aligned to
``ontology/02_governance_and_rules.yaml``.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from app.models.schemas import (
    DraftQuoteResponse,
    QuoteRequest,
    VerificationCheckResult,
    VerificationScorecard,
)

logger = logging.getLogger(__name__)

VERIFIED_MOAT_REGISTRY: frozenset[str] = frozenset(
    {
        "MOAT-NEA-RAD",
        "MOAT-BCA-ISO",
        "MOAT-BTU-CLAMP",
        "MOAT-JI-SIL2",
    }
)

# Forbidden internal / Tier-2 / Tier-3 / coaching tokens that must NEVER appear
# in customer-facing proposal_draft or solution_summary text.
FORBIDDEN_CUSTOMER_TOKENS: tuple[str, ...] = (
    "cost_price",
    "net_buy_cost",
    "quote_gross_margin_pct",
    "quote_total_cost",
    "tier_3_restricted_executive",
    "tier_2_internal_operational",
    "routing department",
    "outdoor sales brief",
    "moat-",
    "share the load",
    "call emerson",
    "xai_api_key",
    "internal draft — do not send",
)


class VerificationService:
    """Deterministic VER-01..VER-05 verification engine."""

    def evaluate(
        self,
        response: DraftQuoteResponse,
        request: QuoteRequest,
        internal_costing: dict[str, Any] | None = None,
    ) -> VerificationScorecard:
        """Run all 5 ontology verification checks and return a structured scorecard."""
        gov = response.governance_report
        costing = internal_costing or {}
        checks: list[VerificationCheckResult] = [
            self._check_ver_01(response),
            self._check_ver_02(response, costing),
            self._check_ver_03(response, request, costing),
            self._check_ver_04(response),
            self._check_ver_05(response),
        ]

        passed = sum(1 for c in checks if c.status == "PASS")
        high_failures = sum(1 for c in checks if c.status == "FAIL" and c.materiality == "HIGH")
        any_fail = any(c.status == "FAIL" for c in checks)
        any_warn = any(c.status == "WARN" for c in checks)

        if any_fail:
            overall = "FAIL"
        elif any_warn:
            overall = "PASS_WITH_WARNINGS"
        else:
            overall = "PASS"

        logger.info(
            "Verification scorecard computed: %d/%d PASS, overall=%s, high_failures=%d",
            passed,
            len(checks),
            overall,
            high_failures,
        )
        return VerificationScorecard(
            overall_status=overall,
            passed_count=passed,
            total_count=len(checks),
            high_materiality_failures=high_failures,
            checks=checks,
        )

    @staticmethod
    def _check_ver_01(response: DraftQuoteResponse) -> VerificationCheckResult:
        """VER-01: Datasheet citation & physics-quarantine integrity."""
        gov = response.governance_report
        excluded_codes = {p.product_code for p in (gov.excluded_products if gov else [])}
        line_codes = {li.product_code for li in response.line_items}
        leaked_excluded = excluded_codes & line_codes

        if leaked_excluded:
            return VerificationCheckResult(
                check_id="VER-01",
                title="Datasheet Citation & Physics Quarantine",
                status="FAIL",
                materiality="HIGH",
                detail=f"Physics-excluded SKU(s) leaked into BOM line items: {sorted(leaked_excluded)}",
            )

        missing_source = [
            m.product_code for m in response.matched_products if not (m.source_file or "").strip()
        ]
        if missing_source:
            return VerificationCheckResult(
                check_id="VER-01",
                title="Datasheet Citation & Physics Quarantine",
                status="WARN",
                materiality="MEDIUM",
                detail=f"Matched product(s) missing source datasheet filename: {missing_source}",
            )

        if gov and gov.catalog_gap_alert:
            return VerificationCheckResult(
                check_id="VER-01",
                title="Datasheet Citation & Physics Quarantine",
                status="WARN",
                materiality="HIGH",
                detail="Catalog coverage gap flagged; primary instrument marked TBD instead of silent substitution.",
            )

        return VerificationCheckResult(
            check_id="VER-01",
            title="Datasheet Citation & Physics Quarantine",
            status="PASS",
            materiality="HIGH",
            detail=(
                f"All {len(response.matched_products)} surviving SKU(s) cite source datasheets "
                "and zero physics-excluded SKUs entered the BOM."
            ),
        )

    @staticmethod
    def _check_ver_02(
        response: DraftQuoteResponse,
        costing: dict[str, Any],
    ) -> VerificationCheckResult:
        """VER-02: Zero Tier 2/3 costing, margin, or internal-coaching leakage in customer text."""
        customer_blob = f"{response.solution_summary}\n{response.proposal_draft}".lower()
        leaks: list[str] = [tok for tok in FORBIDDEN_CUSTOMER_TOKENS if tok in customer_blob]

        # Check explicit internal commercial margin phrasing
        if re.search(r"\bgp\s+is\s+already|\bfurther\s+\d+(?:\.\d+)?%\s+discount", customer_blob):
            leaks.append("internal_margin_or_discount_note")

        # Check whether confidential buy cost slipped into customer-facing text
        total_cost = costing.get("quote_total_cost")
        if isinstance(total_cost, (int, float)) and total_cost > 0:
            cost_str = f"{total_cost:.2f}"
            if cost_str in customer_blob:
                leaks.append(f"buy_cost:{cost_str}")

        if leaks:
            return VerificationCheckResult(
                check_id="VER-02",
                title="Zero Tier 2/3 & Internal Data Leakage",
                status="FAIL",
                materiality="HIGH",
                detail=f"Restricted internal/costing token(s) detected in customer draft: {leaks}",
            )

        return VerificationCheckResult(
            check_id="VER-02",
            title="Zero Tier 2/3 & Internal Data Leakage",
            status="PASS",
            materiality="HIGH",
            detail="Customer-facing narrative is clean: zero Tier 2/3 costs, margins, MOAT IDs, or internal coaching detected.",
        )

    @staticmethod
    def _check_ver_03(
        response: DraftQuoteResponse,
        request: QuoteRequest,
        costing: dict[str, Any],
    ) -> VerificationCheckResult:
        """VER-03: Mandatory GM approval gate & release-block enforcement."""
        gov = response.governance_report
        if gov is None:
            return VerificationCheckResult(
                check_id="VER-03",
                title="Mandatory GM Approval Gate Enforcement",
                status="FAIL",
                materiality="HIGH",
                detail="Governance report missing — cannot verify GM approval gates.",
            )

        gp = costing.get("quote_gross_margin_pct")
        requires_gm = (
            gov.is_systems_project
            or request.is_special_project_discount
            or bool(gov.principal_cofunding_action)
            or (gp is not None and gp < gov.required_gp_floor_pct)
        )
        if requires_gm and (not gov.gm_approval_triggers or not gov.release_blocked):
            return VerificationCheckResult(
                check_id="VER-03",
                title="Mandatory GM Approval Gate Enforcement",
                status="FAIL",
                materiality="HIGH",
                detail="GM approval condition met, but gate trigger or release block was not enforced.",
            )

        gate_ids = [g.gate_id for g in gov.gm_approval_triggers]
        if gate_ids:
            return VerificationCheckResult(
                check_id="VER-03",
                title="Mandatory GM Approval Gate Enforcement",
                status="PASS",
                materiality="HIGH",
                detail=f"Release properly blocked with GM gate(s): {', '.join(gate_ids)}.",
            )
        return VerificationCheckResult(
            check_id="VER-03",
            title="Mandatory GM Approval Gate Enforcement",
            status="PASS",
            materiality="HIGH",
            detail="Standard supply meets margin/governance criteria; no GM escalation required.",
        )

    @staticmethod
    def _check_ver_04(response: DraftQuoteResponse) -> VerificationCheckResult:
        """VER-04: Commercial & engineering context completeness."""
        gov = response.governance_report
        if gov is None:
            return VerificationCheckResult(
                check_id="VER-04",
                title="Context Completeness & Clarification Gate",
                status="FAIL",
                materiality="MEDIUM",
                detail="Governance report missing.",
            )

        if gov.context_status == "Complete":
            return VerificationCheckResult(
                check_id="VER-04",
                title="Context Completeness & Clarification Gate",
                status="PASS",
                materiality="MEDIUM",
                detail="Commercial and technical context verified complete.",
            )

        has_questions = bool(gov.outdoor_sales_brief_card or gov.engineering_clarifications)
        if has_questions:
            return VerificationCheckResult(
                check_id="VER-04",
                title="Context Completeness & Clarification Gate",
                status="PASS",
                materiality="MEDIUM",
                detail=(
                    f"Incomplete context ({gov.context_status}) safely flagged with "
                    f"{len(gov.outdoor_sales_brief_card)} Outdoor Sales + "
                    f"{len(gov.engineering_clarifications)} Engineering questions."
                ),
            )

        return VerificationCheckResult(
            check_id="VER-04",
            title="Context Completeness & Clarification Gate",
            status="FAIL",
            materiality="MEDIUM",
            detail="Context flagged incomplete without generating actionable clarification questions.",
        )

    @staticmethod
    def _check_ver_05(response: DraftQuoteResponse) -> VerificationCheckResult:
        """VER-05: Verified moat registry & G&A sizing authority integrity."""
        gov = response.governance_report
        if gov is None:
            return VerificationCheckResult(
                check_id="VER-05",
                title="Verified Moats & Sizing Authority Integrity",
                status="FAIL",
                materiality="MEDIUM",
                detail="Governance report missing.",
            )

        unverified = [m for m in gov.leveraged_moats if m not in VERIFIED_MOAT_REGISTRY]
        if unverified:
            return VerificationCheckResult(
                check_id="VER-05",
                title="Verified Moats & Sizing Authority Integrity",
                status="FAIL",
                materiality="MEDIUM",
                detail=f"Unverified moat code(s) referenced: {unverified}",
            )

        return VerificationCheckResult(
            check_id="VER-05",
            title="Verified Moats & Sizing Authority Integrity",
            status="PASS",
            materiality="MEDIUM",
            detail=(
                f"All {len(gov.leveraged_moats)} moat(s) verified against registry; "
                f"sizing authority = {gov.sizing_authority}."
            ),
        )
