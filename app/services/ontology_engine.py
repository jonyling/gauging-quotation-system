"""Deterministic SI-OS Ontology Engine for Gauging & Automation Pte. Ltd.

Loads machine-readable rules from ``ontology/*.yaml`` (with graceful built-in
defaults if PyYAML is unavailable) and enforces:
  1. Department routing (Systems / Projects >= 50% GP vs. Indoor Sales >= 25% GP)
  2. Context Completeness Gate (Outdoor Sales Brief Card + Engineering Clarifications)
  3. Engineering Physics & Anti-Bias Guardrails (low conductivity, viscosity, pre-pump NPSH)
  4. Strategic Cross-Sell & Moat Detection (DC Audit, Green Fuels, Carbon MRV, Nucleonic, IIoT)
  5. Mandatory GM Approval Gates & Tier 2/3 LLM Data Isolation
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.core.config import PROJECT_ROOT
from app.models.schemas import (
    ApprovalGateTrigger,
    CrossSellOpportunity,
    OntologyGovernanceReport,
    PhysicsGuardrailAlert,
    ProductMatch,
    QuoteLineItem,
    QuoteRequest,
    StructuredRequirements,
)

logger = logging.getLogger(__name__)

# Keys that belong strictly to Tier 2 (Internal Costing) or Tier 3 (Restricted Executive)
# and must NEVER enter external LLM prompt context or customer-facing outputs.
RESTRICTED_METADATA_KEYS: frozenset[str] = frozenset(
    {
        "quote_total_cost",
        "quote_total_list",
        "quote_gross_margin_pct",
        "pricing_model",
        "distributor_discount_pct",
        "special_discount_pct",
        "cost_price",
        "net_buy_cost",
        "internal_costing",
    }
)

DEFAULT_SYSTEMS_KEYWORDS: tuple[str, ...] = (
    "flowmetering system",
    "flow metering system",
    "metering system",
    "dosing system",
    "tank gauging system",
    "de-watering system",
    "skid metering",
    "custody transfer system",
    "sampling system",
    "overfill system",
)

DEFAULT_PHYSICS_RULES: list[dict[str, Any]] = [
    {
        "rule_id": "ENG-PHYS-01-LOW-COND",
        "name": "Low Conductivity Fluid — Exclude Electromagnetic (Magflow) Meters",
        "severity": "CRITICAL",
        "trigger_keywords": [
            "low conductivity",
            "non-conductive",
            "dielectric",
            "deionized",
            "glycol coolant",
            "synthetic coolant",
        ],
        "excluded_technologies": [
            "electromagnetic",
            "magflow",
            "mag 5100",
            "mag 1100",
            "mag 3100",
            "magmeter",
        ],
        "recommended_technologies": [
            "Coriolis Mass Flow (e.g., Siemens SITRANS FC / Sensia / Bopp & Reuther)",
            "Positive Displacement / Oval Wheel (e.g., Bopp & Reuther)",
        ],
        "warning_message": (
            "Low-conductivity fluid detected: DO NOT quote Electromagnetic (Magflow) flow meters "
            "(they require conductive liquids, typically >= 5 uS/cm). Evaluate Coriolis Mass Flow "
            "or Oval Wheel / Positive Displacement meters instead."
        ),
    },
    {
        "rule_id": "ENG-PHYS-02-VISCOUS",
        "name": "Viscous Fluid — Avoid Turbine/Orifice & Confirm Exact cP/cSt",
        "severity": "WARNING",
        "trigger_keywords": [
            "viscous",
            "high viscosity",
            "thick fluid",
            "heavy oil",
            "syrup",
            "polymer",
        ],
        "excluded_technologies": ["turbine", "orifice", "vortex"],
        "recommended_technologies": [
            "Coriolis Mass Flow",
            "Oval Wheel / Positive Displacement (Bopp & Reuther)",
        ],
        "warning_message": (
            "Viscous fluid suspected: Avoid standard Turbine or Vortex flow meters (severe accuracy "
            "drift and pressure drop at low Reynolds numbers). Request exact dynamic viscosity (cP) "
            "across min/max operating temperatures and density before final sizing."
        ),
    },
    {
        "rule_id": "ENG-PHYS-03-PUMP-SUCTION",
        "name": "Pre-Pump (Suction Side) Installation — Critical NPSH & Cavitation Risk",
        "severity": "CRITICAL",
        "trigger_keywords": [
            "before the pumping station",
            "before pump",
            "upstream of pump",
            "pump suction",
            "suction side",
            "inlet of pump",
        ],
        "excluded_technologies": [],
        "recommended_technologies": [
            "Evaluate relocating meter to pump DISCHARGE side",
            "If suction-side is mandatory, size Coriolis/PD specifically for ultra-low dP vs NPSHa",
        ],
        "warning_message": (
            "CRITICAL HYDRAULIC RISK (Suction Side of Pump): Installing a flow meter (especially "
            "Coriolis or Positive Displacement on a viscous fluid) upstream of a pumping station "
            "creates pressure drop that can starve pump NPSHa and cause cavitation. Confirm suction "
            "pressure, vapor pressure, available NPSHa, max allowable dP, and ask whether the meter "
            "can be relocated to the pump DISCHARGE side."
        ),
    },
]

DEFAULT_CROSS_SELL_PILLARS: list[dict[str, Any]] = [
    {
        "pillar_id": "PIL-01-DC-AUDIT",
        "name": "Data Centre Liquid Cooling & Thermal/Water Verification",
        "commercial_models": ["Fixed_Fee_Audit", "Annual_AMC_Retainer", "Turnkey_BCA_Package"],
        "leveraged_moats": ["MOAT-BTU-CLAMP", "MOAT-BCA-ISO"],
        "trigger_keywords": [
            "datacentre",
            "data centre",
            "data center",
            "cdu",
            "chilled water",
            "coolant",
            "btu",
            "pue",
            "liquid cooling",
            "pub sub-metering",
            "dew point",
        ],
        "recommended_addon": (
            "Offer Fixed-Fee Liquid-Cooling / Chilled-Water Verification Audit (leveraging G&A's "
            "Contrec BTU & portable clamp-on ultrasonic flow gear) + Annual Calibration AMC "
            "aligned to IMDA Green DC (PUE 1.25 / SS 715) and PUB sub-metering."
        ),
    },
    {
        "pillar_id": "PIL-02-GREEN-FUEL",
        "name": "Green Fuels, Ammonia Bunkering & Tank Safety Instrumentation",
        "commercial_models": ["Turnkey_BCA_Package", "Annual_AMC_Retainer"],
        "leveraged_moats": ["MOAT-JI-SIL2", "MOAT-BCA-ISO"],
        "trigger_keywords": [
            "tank gauging",
            "fpso",
            "ammonia",
            "hydrogen",
            "methanol",
            "saf",
            "sil 2",
            "ihla",
            "overfill",
            "api 2350",
            "custody transfer",
        ],
        "recommended_addon": (
            "Position turnkey BCA Tank Safety Package: Rosemount Tank Gauging + SIL 2 IHLA "
            "overfill protection + JISKOOT fiscal sampling / toxic gas detection."
        ),
    },
    {
        "pillar_id": "PIL-03-COMPLIANCE",
        "name": "Compliance-as-a-Service (Carbon Tax MRV, NEA Nucleonic Desk & EaaS)",
        "commercial_models": ["Fixed_Fee_Audit", "Annual_AMC_Retainer", "EaaS_Subscription"],
        "leveraged_moats": ["MOAT-NEA-RAD", "MOAT-BTU-CLAMP", "MOAT-BCA-ISO"],
        "trigger_keywords": [
            "carbon tax",
            "mrv",
            "uncertainty",
            "fuel gas",
            "boiler",
            "berthold",
            "nucleonic",
            "radioactive",
            "gamma",
            "lta",
            "mrt",
            "tunnelling",
            "rental",
        ],
        "recommended_addon": (
            "Propose Annual Carbon-Audit Metering Uncertainty Health Check or turnkey NEA "
            "Nucleonic Licensing, RSO Advisory & End-of-Life Disposal Retainer / EaaS skid rental."
        ),
    },
    {
        "pillar_id": "PIL-04-IIOT",
        "name": "Brownfield IIoT Retrofit & Managed Monitoring",
        "commercial_models": ["Turnkey_BCA_Package", "EaaS_Subscription", "Annual_AMC_Retainer"],
        "leveraged_moats": ["MOAT-BTU-CLAMP", "MOAT-JI-SIL2"],
        "trigger_keywords": [
            "4-20ma",
            "modbus",
            "hart",
            "mqtt",
            "lorawan",
            "remote monitoring",
            "oil-on-water",
            "leakwise",
            "separator alarm",
        ],
        "recommended_addon": (
            "Bundle retrofit industrial edge gateway (HART/Modbus-to-MQTT/LoRaWAN) for 24/7 "
            "remote health, leak alerts, and automated monthly thermal/flow reporting."
        ),
    },
]


class OntologyEngine:
    """Deterministic business-rule and governance engine backed by ``ontology/*.yaml``."""

    def __init__(self, ontology_dir: Path | None = None) -> None:
        self.ontology_dir = ontology_dir or (PROJECT_ROOT / "ontology")
        self.entities_doc: dict[str, Any] = self._load_yaml("01_entities_and_relationships.yaml")
        self.governance_doc: dict[str, Any] = self._load_yaml("02_governance_and_rules.yaml")

    def _load_yaml(self, filename: str) -> dict[str, Any]:
        """Load a YAML file safely; degrade gracefully if PyYAML or file is absent."""
        path = self.ontology_dir / filename
        if not path.exists():
            logger.warning("Ontology file not found at %s; using built-in defaults.", path)
            return {}
        try:
            import yaml  # type: ignore

            loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                logger.info("Loaded ontology file: %s", path.name)
                return loaded
            return {}
        except ImportError:
            logger.info("PyYAML not installed; OntologyEngine using built-in rule defaults.")
            return {}
        except OSError as exc:
            logger.error("Failed reading ontology file %s: %s", path, exc)
            return {}
        except Exception as exc:  # noqa: BLE001 - defensive fallback per coding guidelines
            logger.error("Unexpected error parsing ontology file %s: %s", path, exc)
            return {}

    def _systems_keywords(self) -> list[str]:
        routing = self.governance_doc.get("department_routing", [])
        for entry in routing:
            if entry.get("route_id") == "ROUTE-SYS-PROJ" and entry.get("trigger_keywords"):
                return [str(k).lower() for k in entry["trigger_keywords"]]
        return list(DEFAULT_SYSTEMS_KEYWORDS)

    def _physics_rules(self) -> list[dict[str, Any]]:
        yaml_rules = self.governance_doc.get("engineering_physics_guardrails")
        if isinstance(yaml_rules, list) and yaml_rules:
            enriched = []
            for r in yaml_rules:
                severity = "CRITICAL" if r.get("rule_id") in (
                    "ENG-PHYS-01-LOW-COND",
                    "ENG-PHYS-03-PUMP-SUCTION",
                ) else "WARNING"
                enriched.append({**r, "severity": r.get("severity", severity)})
            return enriched
        return DEFAULT_PHYSICS_RULES

    def classify_and_route(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
    ) -> tuple[str, bool, float]:
        """Classify Standard Supply vs. Systems Project and return (department, is_systems, gp_floor)."""
        combined = f"{request.project_name} {request.requirements_text} {' '.join(structured_req.instrument_types)}".lower()

        if request.is_systems_project is not None:
            is_systems = request.is_systems_project
        else:
            is_systems = any(kw in combined for kw in self._systems_keywords())

        if is_systems:
            logger.info("Ontology routing: Project Management / Systems (GP floor >= 50%%)")
            return "Project Management / Systems", True, 50.0

        logger.info("Ontology routing: Indoor Sales (GP floor >= 25%%)")
        return "Indoor Sales", False, 25.0

    def evaluate_context_completeness(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
    ) -> tuple[str, list[str], list[str]]:
        """Enforce Context Completeness Gate to prevent blind pricing & defensive over-spec."""
        lower = f"{request.project_name} {request.requirements_text}".lower()
        outdoor_brief: list[str] = []
        eng_clarifications: list[str] = []

        if (
            not request.outdoor_sales_briefed
            or request.project_stage == "Unknown"
            or request.price_sensitivity == "Unknown"
        ):
            outdoor_brief = [
                "Project stage: Is this budgetary, an active tender, or an urgent replacement?",
                "Commercial posture: Is the buyer price-sensitive (competitive bid) or spec-driven?",
                "Competition & budget: Are competing brands/vendors or target budgets known?",
                "Strategic account & upsell: Can we pitch a verification audit, turnkey system scope, or AMC?",
                "Project history & channel check: Have we ever sold to this project before — if yes, who was the customer and what was the context of that sale?",
                "End-user AVL: Does the end-user have an Approved Vendor List (AVL), and which of our principals are approved?",
                "Value-chain role: Is the enquiring customer the main EPC or a package/skid supplier to the EPC?",
            ]

        unconfirmed_markers = ("not confirmed", "tbc", "tbd", "not finalized", "unconfirmed")
        has_unconfirmed = any(m in lower for m in unconfirmed_markers)
        if has_unconfirmed:
            eng_clarifications.append(
                "Process specs are marked unconfirmed — obtain full fluid datasheet (MSDS / physical properties) before binding quotation."
            )
        if not structured_req.measurement_parameters:
            eng_clarifications.append(
                "Confirm operating flow range (min/normal/max), line size, operating pressure, and operating temperature."
            )
        if not structured_req.hazardous_area:
            eng_clarifications.append(
                "Confirm hazardous area classification (Safe Area vs. Ex Zone 0/1/2) and any SIL / electrical approval requirements."
            )
        if "viscous" in lower or "viscosity" in lower:
            eng_clarifications.append(
                "Confirm exact dynamic viscosity (cP / cSt) across min/max operating temperatures and fluid density (kg/m3)."
            )
        if "low conductivity" in lower or "coolant" in lower:
            eng_clarifications.append(
                "Confirm fluid electrical conductivity (uS/cm) and chemical compatibility with wetted elastomers/alloys (e.g., 316L, Hastelloy, PTFE)."
            )
        if any(k in lower for k in ("before the pumping station", "before pump", "pump suction", "suction side")):
            eng_clarifications.append(
                "Confirm suction pressure, fluid vapor pressure, pump NPSHa, max allowable meter dP, and whether meter can move to the pump DISCHARGE side."
            )

        # Building / Data Centre / Systems-specific clarifications (avoid redundant prompts on fully specified spares)
        is_dc_or_building = any(
            k in lower for k in ("datacentre", "data centre", "data center", "chilled water", "coolant", "hvac", "building", "green mark")
        )
        is_system_scope = any(kw in lower for kw in self._systems_keywords()) or bool(request.is_systems_project)

        if is_dc_or_building and "green mark" not in lower:
            eng_clarifications.append(
                "Confirm whether BCA Green Building / Green Mark certification (e.g., Green Mark Platinum / SS 715) applies to this project."
            )
        if (is_dc_or_building or is_system_scope or has_unconfirmed) and "calibration" not in lower:
            eng_clarifications.append(
                "Confirm whether yearly calibration is mandated or if we should assume and propose an annual calibration / verification AMC."
            )
        signal_markers = ("4-20", "4–20", "modbus", "bacnet", "hart", "profibus", "profinet", "mqtt", "analog", "pulse")
        if (is_dc_or_building or is_system_scope or has_unconfirmed) and not any(s in lower for s in signal_markers):
            eng_clarifications.append(
                "Confirm required signal output / BMS or PLC communication protocol (e.g., Modbus RTU/TCP, BACnet, 4-20 mA, HART)."
            )
        accuracy_markers = ("accuracy", "%", "class ", "custody", "uncertainty")
        if (is_dc_or_building or is_system_scope or has_unconfirmed) and not any(a in lower for a in accuracy_markers):
            eng_clarifications.append(
                "Confirm required measurement accuracy / repeatability (e.g., Green Mark / billing grade vs. general process monitoring) to avoid over-specification."
            )

        if eng_clarifications:
            status = "Needs_Customer_Clarification"
        elif outdoor_brief:
            status = "Needs_Outdoor_Sales_Input"
        else:
            status = "Complete"

        return status, outdoor_brief, eng_clarifications

    def evaluate_engineering_physics(
        self,
        requirements_text: str,
        matched_products: list[ProductMatch],
    ) -> tuple[list[PhysicsGuardrailAlert], str]:
        """Detect fluid-physics / hydraulic traps and cross-principal retrieval bias."""
        lower = requirements_text.lower()
        alerts: list[PhysicsGuardrailAlert] = []

        for rule in self._physics_rules():
            triggers = [str(k).lower() for k in rule.get("trigger_keywords", [])]
            if any(t in lower for t in triggers):
                excluded_terms = [str(e).lower() for e in rule.get("excluded_technologies", [])]
                flagged_codes: list[str] = []
                for m in matched_products:
                    haystack = f"{m.product_code} {m.title} {m.category} {m.excerpt}".lower()
                    if any(term in haystack for term in excluded_terms):
                        flagged_codes.append(m.product_code)

                alerts.append(
                    PhysicsGuardrailAlert(
                        rule_id=str(rule.get("rule_id", "ENG-PHYS")),
                        title=str(rule.get("name", "Engineering Physics Guardrail")),
                        severity=str(rule.get("severity", "WARNING")),
                        message=str(rule.get("warning_message", "")).strip(),
                        excluded_technologies=list(rule.get("excluded_technologies", [])),
                        recommended_technologies=list(rule.get("recommended_technologies", [])),
                        flagged_product_codes=flagged_codes,
                    )
                )

        brands = {m.brand.strip().lower() for m in matched_products if m.brand and m.brand.strip()}
        cross_principal_note = ""
        if matched_products and len(brands) <= 1:
            cross_principal_note = (
                "Cross-Principal Check (CTX-03): RAG candidates came from <=1 brand. "
                "Compare at least 2 suitable principals/technologies before quoting to avoid "
                "'most technically convenient' bias."
            )

        return alerts, cross_principal_note

    def quarantine_physics_excluded_matches(
        self,
        requirements_text: str,
        matched_products: list[ProductMatch],
    ) -> tuple[list[ProductMatch], list[ProductMatch], list[PhysicsGuardrailAlert], str]:
        """Run physics guardrails BEFORE pricing and quarantine invalid SKUs out of the BOM."""
        physics_alerts, cross_principal_note = self.evaluate_engineering_physics(
            requirements_text, matched_products
        )
        excluded_codes: set[str] = set()
        for alert in physics_alerts:
            excluded_codes.update(alert.flagged_product_codes)

        surviving: list[ProductMatch] = []
        excluded: list[ProductMatch] = []
        for m in matched_products:
            if m.product_code in excluded_codes:
                excluded.append(m)
            else:
                surviving.append(m)

        if excluded:
            logger.warning(
                "Physics quarantine removed %d invalid SKU(s) before pricing: %s",
                len(excluded),
                [m.product_code for m in excluded],
            )
        return surviving, excluded, physics_alerts, cross_principal_note

    @staticmethod
    def detect_catalog_coverage_gap(
        requirements_text: str,
        surviving_matches: list[ProductMatch],
        physics_alerts: list[PhysicsGuardrailAlert],
    ) -> str | None:
        """Detect when local datasheets lack the required measurement technology (e.g., Coriolis/Oval Wheel)."""
        lower = requirements_text.lower()
        needs_coriolis_or_pd = any(
            a.rule_id in ("ENG-PHYS-01-LOW-COND", "ENG-PHYS-02-VISCOUS") for a in physics_alerts
        )
        if needs_coriolis_or_pd:
            tech_markers = ("coriolis", "oval wheel", "positive displacement", "mass flow", "sitrans fc")
            has_suitable = any(
                any(t in f"{m.product_code} {m.title} {m.excerpt}".lower() for t in tech_markers)
                for m in surviving_matches
            )
            if not has_suitable:
                return (
                    "CATALOG COVERAGE GAP: Local datasheet library currently has NO Coriolis Mass Flow "
                    "or Oval Wheel / Positive Displacement meter datasheets matching low-conductivity / "
                    "viscous flow requirements. Do NOT substitute panel indicators or level monitors — "
                    "obtain principal datasheets & factory sizing (Siemens SITRANS FC, Bopp & Reuther, "
                    "or Sensia Measurement)."
                )
        if "flow" in lower and not surviving_matches:
            return (
                "CATALOG COVERAGE GAP: No suitable flowmeter datasheets survived RAG + physics "
                "filtering. Source principal datasheet and factory sizing before quoting."
            )
        return None

    def detect_cross_sell_and_moats(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
    ) -> tuple[list[CrossSellOpportunity], list[str]]:
        """Match incoming RFQ against Strategic Solution Pillars and verified G&A moats."""
        combined = (
            f"{request.customer_name} {request.project_name} "
            f"{request.industry_vertical} {request.requirements_text} "
            f"{' '.join(structured_req.instrument_types)}"
        ).lower()

        opportunities: list[CrossSellOpportunity] = []
        moats: set[str] = set()

        for pillar in DEFAULT_CROSS_SELL_PILLARS:
            keywords = pillar["trigger_keywords"]
            if any(kw in combined for kw in keywords):
                opportunities.append(
                    CrossSellOpportunity(
                        pillar_id=pillar["pillar_id"],
                        pillar_name=pillar["name"],
                        leveraged_moats=list(pillar["leveraged_moats"]),
                        recommended_addon=pillar["recommended_addon"],
                        commercial_models=list(pillar["commercial_models"]),
                    )
                )
                moats.update(pillar["leveraged_moats"])

        if "jurong island" in combined:
            moats.add("MOAT-JI-SIL2")
            moats.add("MOAT-BCA-ISO")

        return opportunities, sorted(moats)

    def evaluate_governance(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
        matched_products: list[ProductMatch],
        internal_costing: dict[str, Any] | None = None,
        excluded_products: list[ProductMatch] | None = None,
        precomputed_physics: tuple[list[PhysicsGuardrailAlert], str] | None = None,
    ) -> OntologyGovernanceReport:
        """Run full deterministic Ontology evaluation and produce OntologyGovernanceReport."""
        routing_dept, is_systems, gp_floor = self.classify_and_route(request, structured_req)
        context_status, outdoor_brief, eng_clarifications = self.evaluate_context_completeness(
            request, structured_req
        )
        if precomputed_physics is not None:
            physics_alerts, cross_principal_note = precomputed_physics
        else:
            physics_alerts, cross_principal_note = self.evaluate_engineering_physics(
                request.requirements_text, matched_products
            )
        quarantined = list(excluded_products or [])
        catalog_gap = self.detect_catalog_coverage_gap(
            request.requirements_text, matched_products, physics_alerts
        )
        cross_sell, moats = self.detect_cross_sell_and_moats(request, structured_req)

        costing = internal_costing or {}
        gross_margin_pct: float | None = costing.get("quote_gross_margin_pct")
        is_special = bool(request.is_special_project_discount)
        data_tier = (
            "Tier_3_Restricted_Executive" if is_special else "Tier_2_Internal_Operational"
        )

        triggers: list[ApprovalGateTrigger] = []

        if is_special:
            triggers.append(
                ApprovalGateTrigger(
                    gate_id="GATE-COMM-SPECIAL-DISC",
                    name="GM Approval for Special Projects / Special Principal Discounts",
                    approver_role="General_Manager",
                    reason=(
                        "Special project / special principal discount flagged — elevated to "
                        "Tier_3_Restricted_Executive and requires explicit GM approval."
                    ),
                )
            )

        if is_systems:
            triggers.append(
                ApprovalGateTrigger(
                    gate_id="GATE-TECH-LARGE-SYS",
                    name="GM Technical Sign-Off for Large Projects & Integrated Systems",
                    approver_role="General_Manager",
                    reason=(
                        "Classified as Systems Project (routed to Project Management / Systems); "
                        "GM technical sign-off is mandatory before quote release."
                    ),
                )
            )
            if gross_margin_pct is None:
                triggers.append(
                    ApprovalGateTrigger(
                        gate_id="GATE-COMM-SYS-GP50",
                        name="GM Commercial Margin Approval (Systems Project < 50% GP)",
                        approver_role="General_Manager",
                        reason=(
                            "Systems project requires >= 50.0% GP floor; pricing is currently TBD "
                            "and must be verified against >= 50% GP or approved by GM."
                        ),
                    )
                )
            elif gross_margin_pct < 50.0:
                triggers.append(
                    ApprovalGateTrigger(
                        gate_id="GATE-COMM-SYS-GP50",
                        name="GM Commercial Margin Approval (Systems Project < 50% GP)",
                        approver_role="General_Manager",
                        reason=(
                            f"Calculated GP ({gross_margin_pct:.2f}%) is below the 50.0% Systems "
                            "Project floor — GM commercial approval required."
                        ),
                    )
                )
        else:
            if gross_margin_pct is not None and gross_margin_pct < 25.0:
                triggers.append(
                    ApprovalGateTrigger(
                        gate_id="GATE-COMM-GP25",
                        name="GM Commercial Margin Approval (Standard Supply < 25% GP)",
                        approver_role="General_Manager",
                        reason=(
                            f"Calculated GP ({gross_margin_pct:.2f}%) is below the 25.0% Standard "
                            "Supply floor — GM commercial approval required."
                        ),
                    )
                )

        if any(op.pillar_id == "PIL-02-GREEN-FUEL" for op in cross_sell) and not any(
            t.gate_id == "GATE-TECH-LARGE-SYS" for t in triggers
        ):
            triggers.append(
                ApprovalGateTrigger(
                    gate_id="GATE-TECH-LARGE-SYS",
                    name="GM Technical Sign-Off for High-Hazard / Tank Safety Scope",
                    approver_role="General_Manager",
                    reason="High-hazard green-fuel / tank safety scope requires GM technical sign-off.",
                )
            )

        release_blocked = (
            bool(triggers)
            or (context_status != "Complete")
            or bool(catalog_gap)
            or any(a.severity == "CRITICAL" for a in physics_alerts)
        )
        pdf_watermark = (
            "INTERNAL DRAFT — DO NOT SEND TO CUSTOMER (PENDING GM APPROVAL / CONTEXT)"
            if release_blocked
            else None
        )

        logger.info(
            "Ontology governance evaluated: dept=%s, gp_floor=%.1f%%, tier=%s, quarantined=%d, triggers=%d, blocked=%s",
            routing_dept,
            gp_floor,
            data_tier,
            len(quarantined),
            len(triggers),
            release_blocked,
        )

        return OntologyGovernanceReport(
            routing_department=routing_dept,
            is_systems_project=is_systems,
            required_gp_floor_pct=gp_floor,
            data_tier=data_tier,
            llm_cost_isolation_enforced=True,
            context_status=context_status,
            outdoor_sales_brief_card=outdoor_brief,
            engineering_clarifications=eng_clarifications,
            physics_alerts=physics_alerts,
            excluded_products=quarantined,
            catalog_gap_alert=catalog_gap,
            cross_principal_note=cross_principal_note,
            cross_sell_opportunities=cross_sell,
            leveraged_moats=moats,
            gm_approval_triggers=triggers,
            release_blocked=release_blocked,
            pdf_watermark=pdf_watermark,
        )

    @staticmethod
    def sanitize_context_for_llm(context: dict[str, Any]) -> dict[str, Any]:
        """Return a Tier-1-only view of pipeline context safe for external LLM calls.

        Strips all Tier 2/3 principal buy costs, list prices, discounts, and GP%
        before SolutionDesignAgent or ProposalGeneratorAgent constructs prompts.
        """
        safe_context: dict[str, Any] = {}
        for key, value in context.items():
            if key in RESTRICTED_METADATA_KEYS:
                continue
            if key == "line_items" and isinstance(value, list):
                safe_items: list[QuoteLineItem] = []
                for item in value:
                    if isinstance(item, QuoteLineItem):
                        safe_items.append(
                            QuoteLineItem(
                                product_code=item.product_code,
                                description=item.description,
                                quantity=item.quantity,
                                unit_price=item.unit_price,
                                list_price=None,
                                cost_price=None,
                                gross_margin_pct=None,
                                line_total=item.line_total,
                                currency=item.currency,
                            )
                        )
                safe_context[key] = safe_items
            elif key == "metadata" and isinstance(value, dict):
                safe_context[key] = {
                    mk: mv for mk, mv in value.items() if mk not in RESTRICTED_METADATA_KEYS
                }
            else:
                safe_context[key] = value

        logger.info("Tier 2/3 data isolation applied before external LLM handoff.")
        return safe_context

    @staticmethod
    def format_tier1_guidance_for_agents(report: OntologyGovernanceReport) -> str:
        """Build a concise Tier-1-safe Ontology brief for SolutionDesign & Proposal agents."""
        sections: list[str] = [
            f"Routing Department: {report.routing_department}",
            f"Context Status: {report.context_status}",
        ]
        if report.catalog_gap_alert:
            sections.append(f"Catalog Coverage Alert:\n- {report.catalog_gap_alert}")
        if report.physics_alerts:
            lines = [f"- [{a.severity}] {a.title}: {a.message}" for a in report.physics_alerts]
            sections.append("Engineering Physics Guardrails:\n" + "\n".join(lines))
        if report.excluded_products:
            ex_codes = ", ".join(p.product_code for p in report.excluded_products)
            sections.append(f"Quarantined / Physics-Excluded SKUs (DO NOT QUOTE): {ex_codes}")
        if report.engineering_clarifications:
            lines = [f"- {q}" for q in report.engineering_clarifications]
            sections.append("Required Technical Clarifications (DO NOT over-specify blindly):\n" + "\n".join(lines))
        if report.cross_sell_opportunities:
            lines = [
                f"- {op.pillar_name} ({', '.join(op.commercial_models)}): {op.recommended_addon}"
                for op in report.cross_sell_opportunities
            ]
            sections.append("Contextual Cross-Sell / Upsell Opportunities:\n" + "\n".join(lines))
        if report.leveraged_moats:
            sections.append("Verified G&A Moats Applicable: " + ", ".join(report.leveraged_moats))
        return "\n\n".join(sections)
