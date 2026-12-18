# Gauging & Automation Pte. Ltd. — SI-OS Operating Skeleton (v1.0)

> **Status:** Validated Baseline (Phase 1 Locked)  
> **Scope:** ~12-person process instrumentation & automation distributor / systems integrator (Singapore)  
> **Anchor Value Stream:** RFQ-to-Quote (connected to 4 strategic rejuvenation pillars)  
> **Primary Systems of Record Today:** Excel workbooks + Email (`enquiry@gauging.com.sg`, direct Outdoor Sales, direct GM)

---

## 1. Organization & Functional Roles (~12 Pax)

| Function | Primary Responsibility | Role in RFQ-to-Quote |
| :--- | :--- | :--- |
| **General Manager (GM)** | Strategic accounts, principal relationships, final risk/margin governance | Direct RFQ intake (key accounts); **mandatory commercial approval if GP < 25%**; **mandatory technical sign-off for large projects & integrated systems**; controls Tier 3 special project discounts |
| **Outdoor Sales / Business Development** | Customer visits, site walks, EPC/end-user discovery, competitive positioning | Direct RFQ intake; owns **Customer & Project Context** (budget, competitor landscape, timeline, strategic importance, cross-sell hooks) |
| **Indoor Sales** | RFQ logging, technical sizing, principal price lookup, costing, quote issuance | Monitors `enquiry@gauging.com.sg`; updates `RFQ-Reg.xlsx`; builds `Costing_Customer_YYYYMMDD.xlsx`; checks `{Principal}-PL-{YYYY}.xlsx`; issues & logs quotes in `Quotation-List_2026.xlsx` |
| **Project Management Team** | Multi-instrument packages, tank gauging/skid systems, documentation, FAT/SAT | Receives won large-project handoffs; technical input on complex bids; downstream owner of submittals & delivery |
| **Service Team** | Installation supervision, commissioning, calibration, BTU/clamp-on flow audits, NEA nucleonic work | Delivers field services & recurring compliance audits; downstream consumer of RAMS, loop-check checklists, and calibration templates |
| **Finance / Administrative** | AR/AP, PO/DO reconciliation, FX, ISO/compliance admin | Billing, collections, supplier settlement, audit trail |

---

## 2. Verified Strategic Moats (Ontology Ground Truth)

All four competitive moats have been **internally verified (`verified_internal`)** as real operational assets:

1. **NEA Radioactive Source License & Nucleonic Services** — Import, transport, installation/commissioning, RSO advisory, and spent-source repatriation/disposal (proven in LTA MRT tunnelling & petrochem).
2. **BCA Contractor Status & ISO 9001 / ISO 45001** — Qualified for million-dollar local engineering packages with recognized quality & HSE systems.
3. **Portable Clamp-On Flow & Contrec BTU Verification Gear + Service Team** — Ready-to-deploy audit capability for chilled-water, liquid-cooling, and thermal/water efficiency verification.
4. **SIL 2 / Rosemount Tank Gauging & Jurong Island HSE Credentials** — 35+ years access and high-hazard custody-transfer/overfill protection track record.

---

## 3. Current Systems of Record (Excel-First Reality)

Rather than fighting a legacy ERP, G&A's SI-OS treats Excel workbooks as the live operational tables mapped onto formal Ontology entities:

| Workbook Pattern | Ontology Entity Mapped | Primary Owner | Data Tier |
| :--- | :--- | :--- | :--- |
| `RFQ-Reg.xlsx` | `RFQ` | Indoor Sales | Tier 2 (Internal) |
| `Costing_Customer_YYYYMMDD.xlsx` | `CostingSheet` / `QuoteLineItem` | Indoor Sales / Outdoor Sales | Tier 2 (Standard) / **Tier 3 (Special Discounts)** |
| `Siemens-PL-2026.xlsx` *(pattern: `{Principal}-PL-{YYYY}.xlsx`)* | `PrincipalPriceBook` | Indoor Sales / GM | Tier 2 (Standard) / **Tier 3 (Special Project Discounts)** |
| `Quotation-List_2026.xlsx` | `Quotation` | Indoor Sales | Tier 2 (Internal) |

---

## 4. Diagnosed RFQ-to-Quote Bottlenecks (Root Causes to Solve)

Audit of real day-to-day operations revealed that the core problem is **NOT typing speed** — it is **missing commercial & application context causing over-specification and mispricing**:

1. **Context Blindness → "Most Technically Convenient" Quoting:** Without project or customer context, Indoor Sales defaults to whichever SKU is easiest/fastest to pull up rather than the best commercial/technical fit.
2. **Outdoor–Indoor Handoff Gap → Blind Standard Pricing:** Standard markups are applied without structured input from Outdoor Sales on competitive pressure, account tier, budget target, or strategic value.
3. **Defensive Over-Engineering → "Most Technically Safe" Quoting:** When process details are missing, Indoor Sales defensively specs the highest-grade / most expensive instrument to avoid technical risk — hurting win rates on competitive bids.

### SI-OS Design Principle (Anti-Over-Specification)
> **Never automate a broken habit.** The SI-OS RFQ-to-Quote workflow must enforce a **Context Completeness Gate** before final sizing and pricing:
> - Surface missing project/commercial context immediately.
> - Generate 2–4 targeted questions for Outdoor Sales (or the customer) instead of silently over-specifying.
> - Where uncertainty remains, structure options (**Fit-for-Purpose / Standard** vs. **High-Spec / Conservative** + **Optional Value-Add Audit/AMC**) instead of one blind overpriced line.

---

## 5. Strategic Rejuvenation Pillars (Embedded Into the Ontology)

Every incoming RFQ is evaluated not only for immediate SKU supply, but also against **4 high-margin growth pillars**:

| Pillar | Target Verticals & Drivers | Core Offer Pattern |
| :--- | :--- | :--- |
| **P1: Data Centre Liquid Cooling & Thermal/Water Audits** | AI Data Centres (IMDA PUE 1.25–1.3, SS 715:2025, Green Mark Platinum, PUB ≥60k m³/yr sub-metering) | Fixed-fee Contrec BTU & clamp-on ultrasonic verification audit → CDU sensor retrofit + AMC |
| **P2: Green Fuels & High-Hazard Tank Safety** | Jurong Island H2-ready power, ammonia terminals/bunkering (MPA TR 148), methanol/SAF, flow-battery tanks | Turnkey BCA package: Rosemount tank gauging + SIL 2 IHLA + JISKOOT sampling + toxic gas detection |
| **P3: Compliance-as-a-Service (Carbon MRV & Nucleonic Desk)** | Carbon-taxable plants (≥25k tCO2e/yr), LTA MRT tunnelling, refineries | Annual Carbon-Audit Metering Health Check; NEA Nucleonic Lifecycle & Disposal Retainer; EaaS rental skids |
| **P4: Brownfield IIoT & Operational Automation** | Legacy 4–20mA tanks, separators, chilled-water loops; internal G&A field engineering | Retrofit edge gateways (HART/Modbus → MQTT/LoRaWAN) + AI-assisted RAMS, loop checks & cal certs |

---

## 6. Governance & Data Access Boundaries

- **Department Routing:**
  - Standard instrumentation supply → **Indoor Sales** (with Outdoor Sales commercial brief).
  - **Systems Projects** (flow metering systems, dosing systems, tank gauging systems, skid packages) → route directly to **Project Management / Systems Department**.
- **Commercial Escalation (GM Approval):**
  - Standard instrumentation supply: auto-route to **GM** whenever calculated `gross_margin_pct < 25.0%`.
  - **Systems Projects:** target GP floor is **≥ 50%** — auto-route to **GM** whenever `gross_margin_pct < 50.0%`.
  - **Special Projects / Special Principal Discounts:** **always** require **GM** approval regardless of margin.
- **Technical Escalation:** Auto-route to **GM** for **large projects & integrated systems** (tank gauging, flow metering/dosing systems, multi-instrument packages, safety/SIL/radioactive systems).
- **Data Access Tiers:**
  - **Tier 1 (Customer-Safe):** Datasheets, public specs, customer sell prices, proposal text.
  - **Tier 2 (Internal Team):** Standard principal price lists/discounts, standard costing sheets, RFQ & Quotation registers (accessible across G&A team; **never exposed to customers or external LLM prompts**).
  - **Tier 3 (Restricted Executive/Project):** Special project discounts, special negotiated principal buy rates, executive bid strategy (**GM / authorized project lead only; strictly isolated from standard team views and external LLM prompts**).
