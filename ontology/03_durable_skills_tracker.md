# AI Durable Skills Tracker — G&A SI-OS Build Journey

Aligned to **Grok University's AI Durable Skills Framework** (2 Families · 7 Domains · 28 Durable Skills) and **5 AI Adoption Maturity Levels**.  
Every phase of building G&A's SI-OS deliberately practices specific skills on real work using the **3-step JTBD loop**:
1. Pick 1 *AI Thinking* skill + 1 *AI Fluency* skill
2. Write a Task Statement (`Verb + Object + Context`)
3. Verify the deliverable on real work

---

## Day 1 Completed — Phase 1 Locked & Phase 2 v1 Ontology Foundation

### Skills Practiced Today (6 of 28)

| Family | Domain | Skill | How You Practiced It Today | Verification Artifact |
| :--- | :--- | :--- | :--- | :--- |
| **AI Thinking** | Critical Reasoning | **Frame the problem** | Scoped the SI-OS to a 12-pax Excel-driven distributor, anchored on RFQ-to-Quote + principal cost protection, and clarified sandbox-to-pitch intent | `ontology/00_company_operating_skeleton.md` |
| **AI Thinking** | Critical Reasoning | **Map system-wide effects** | Connected strategic business rejuvenation (DC cooling, green fuels, Carbon MRV, NEA nucleonics) into the Ontology so AI doesn't just automate a shrinking box-moving workflow | `ontology/01_entities_and_relationships.yaml` (Layer 1) |
| **AI Thinking** | Judgment & Accountability | **Form independent judgments** | Corrected AI's initial assumptions with real ground truth (25% GP threshold, large-project GM tech sign-off, 3 real quoting pain points) instead of deferring by default | `ontology/02_governance_and_rules.yaml` |
| **AI Fluency** | Instruction & Context | **Supply relevant context** | Supplied exact org structure, real Excel workbooks (`RFQ-Reg.xlsx`, `Costing_Customer_YYYYMMDD.xlsx`, `Siemens-PL-2026.xlsx`, `Quotation-List_2026.xlsx`), and strategic context | `ontology/01_entities_and_relationships.yaml` (Layers 2–3) |
| **AI Fluency** | Output Verification | **Check sources and facts** | Fact-checked all 4 G&A moats against first-hand internal knowledge (`verified_internal`) while tagging external 2026 regulatory stats as `hypothesis_to_verify` until primary-source checked | `ontology/01_entities_and_relationships.yaml` (`verification_status`) |
| **AI Fluency** | Agent & Workflow Ops | **Protect data and privacy** | Defined 3-tier access rules (isolating Tier 2 standard costs from LLMs/customers and Tier 3 special discounts to GM/Lead) + anonymized public social posts | `ontology/02_governance_and_rules.yaml` (`data_tiers`) |

### Today's Upgraded JTBD Task Statement (Day 1)
> *"Map G&A's 6-function operating model, Excel handoffs, verified strategic moats, and RFQ-to-Quote governance rules into a machine-readable v1 Ontology so AI agents solve context-blind over-specification while protecting principal cost data."*

---

## Day 2 Completed — Ontology Wired Into Code + Data Isolation & Physics Guardrails

### Day 2 JTBD Task Statement (User-Authored)
> *"Integrate v1 Ontology into the quotation process and enforce data isolation, contextualize the task so that cross and upselling to the customer are possible, and also for special project / discounts, the approval should come from the GM."*

#### Additional Skills Practiced on Day 2 (+7 New → 13 of 28 Total)

| Family | Domain | Skill | How You Practiced It on Day 2 | Verification Artifact |
| :--- | :--- | :--- | :--- | :--- |
| **AI Fluency** | Delegation | **Break work into tasks** | Split the quotation pipeline into Human (Outdoor Sales / Systems / GM), Deterministic Python (local costing, routing, physics gates), and Tier-1-only LLM steps | `agents/orchestrator.py` |
| **AI Fluency** | Delegation | **Judge what to delegate** | Added real Systems/Projects department routing (`>= 50% GP` floor vs `>= 25%` Standard) and GM approval for special project discounts | `ontology/02_governance_and_rules.yaml`, `app/services/ontology_engine.py` |
| **AI Thinking** | Critical Reasoning | **Think critically** | Supplied a real-world engineering trap RFQ (Google Jurong Island DC low-conductivity viscous coolant upstream of pump) to stress-test the system | `tests/test_ontology_day2.py` |
| **AI Thinking** | Critical Reasoning | **Detect bias in AI output** | Caught naive RAG/LLM "coolant -> Magflow" and "viscous -> Turbine" bias plus pre-pump NPSH cavitation risk using deterministic physics guardrails | `app/services/ontology_engine.py` (`evaluate_engineering_physics`) |
| **AI Fluency** | Output Verification | **Evaluate AI output** | Audited the live verbatim Outdoor Sales Brief Card & Engineering Clarifications against real Singapore EPC/DC sales practice and spotted 7 missing high-value questions | `app/services/ontology_engine.py` |
| **AI Fluency** | Instruction & Context | **Refine output through feedback** | Upgraded Context Gate via targeted feedback: added project sales history (channel-conflict check), end-user AVL, EPC vs package supplier, BCA Green Mark, yearly calibration/AMC, BMS protocol, and required accuracy | `ontology/02_governance_and_rules.yaml`, `tests/test_ontology_day2.py` |
| **AI Thinking** | Adaptive Learning | **Share effective AI practices** | Published anonymized daily build-in-public insights (LinkedIn & X) translating industrial ontology & AI skills into reusable patterns | Day 1 & Day 2 posts |

---

## Full 28-Skill Mastery Map (19 of 28 Practiced)

### Family 1: AI Thinking (12 Skills)
- **Critical Reasoning**
  - [x] Frame the problem *(Day 1)*
  - [x] Think critically *(Day 2: Stress-tested Ontology with Jurong Island DC coolant RFQ)*
  - [x] Map system-wide effects *(Day 1)*
  - [x] Detect bias in AI output *(Day 2: Caught Magflow / single-brand RAG bias via physics & cross-principal guardrails)*
- **Judgment & Accountability**
  - [x] Calibrate trust in AI *(Day 3: Enforced materiality-first evaluation and G&A Engineering sizing authority vs. low-confidence principal escalation across 5 real RFQs)*
  - [x] Form independent judgments *(Day 1–3: Added Systems >=50% GP floor, G&A sizing policy, and Emerson co-funding escalation)*
  - [ ] Weigh ethical impact *(Day 5: Governance, safety liability, fair commercial use)*
  - [x] Own AI-assisted outcomes *(Day 3: Built persistent CSV audit trail `data/quote_audit_log.csv` + GM sign-off workflow & separate Internal Review Sheet)*
  - [ ] Disclose AI use *(Day 4: Internal & customer disclosure norms)*
- **Adaptive Learning**
  - [ ] Adapt to new AI capabilities *(Day 5: Model/tool evolution review)*
  - [ ] Experiment with AI approaches *(Day 4: Compare single-pass vs Context-Gate quoting)*
  - [x] Share effective AI practices *(Day 1–3: Anonymized LinkedIn/X build-in-public)*

### Family 2: AI Fluency (16 Skills)
- **Delegation**
  - [x] Break work into tasks *(Day 2: Decomposed RFQ-to-Quote into Human vs Deterministic Python vs LLM)*
  - [x] Judge what to delegate *(Day 2–3: Defined Systems/Projects routing, GM gates, G&A vs Principal sizing boundary, and Tier 1/2/3 boundaries)*
  - [x] Select AI tools and models *(Day 3: Separated deterministic Python physics/RAG expansion, ReportLab PDF rendering, and Tier-1-isolated LLM generation)*
  - [x] Define acceptance criteria *(Day 3: Built executable materiality-first `VER-01`..`VER-05` scorecard + 5-RFQ Golden Benchmark Suite)*
- **Instruction & Context**
  - [ ] Write effective prompts *(Day 4: Refine SolutionDesign & Proposal prompts for tiered options)*
  - [x] Supply relevant context *(Day 1–3: Supplied 5 nuanced real-world RFQs including valves/flow computers/chemical analysis, Universal Terminal co-funding, variable ammonia quality, and BTU standard drift)*
  - [x] Refine output through feedback *(Day 2–3: Split clean Customer Proposal PDF from Internal Governance Review Sheet; fixed 4 PDF/narrative defects)*
  - [ ] Standardize reusable instructions *(Day 4: Package Ontology rules into reusable Agent Skills)*
- **Output Verification**
  - [x] Evaluate AI output *(Day 2–3: Inspected verbatim Context Gate & PDF outputs with materiality-first judgment)*
  - [x] Check sources and facts *(Day 1–3: Surgical 4-pillar datasheet fill — 1,071 PDFs / 1,018 `.txt` + `VER-01` datasheet citation check)*
  - [x] Review AI reasoning *(Day 3: Audited end-to-end prompt chain; caught and sealed Phase A0 Intake Tier-3 leak)*
  - [x] Diagnose AI errors *(Day 3: Fixed pre-RAG Coriolis/Oval Wheel gap, ReportLab XML/Markdown bugs, truncation, and Phase A0 redaction)*
- **Agent & Workflow Operations**
  - [ ] Orchestrate multiple agents *(Day 5: Multi-department handoff: Sales -> Systems -> Service -> Finance)*
  - [ ] Integrate AI into workflows *(Day 4: Wire Streamlit UI + Excel ingestion for `RFQ-Reg.xlsx` & `Costing`)*
  - [ ] Intervene on agent drift *(Day 5: Weekly exception & drift review loop)*
  - [x] Protect data and privacy *(Day 1 designed; Day 2 enforced Phase C; Day 3 sealed Phase A0 Intake + dual-PDF boundary!)*

---

## Day 3 Completed — Automated Eval-Audit Loop, Physics-Aware RAG & Dual PDFs

### Day 3 Upgraded JTBD Task Statement
> *"Construct an automated, materiality-first eval-audit loop (`VER-01`..`VER-05` + 5-RFQ golden benchmark suite) over G&A's SI-OS quotation pipeline, separating clean Customer-Ready Draft PDFs from Internal Governance & Sales Review Sheets while calibrating sizing authority and sealing Tier-3 commercial confidentiality."*

### Shipped in Code
- [x] **Surgical 4-Pillar Datasheet Fill + Pre-RAG Physics Query Expansion:** Expanded local knowledge base to 1,071 PDFs / 1,018 `.txt` files (cataloged in [`config/datasheet_sources.yaml`](../config/datasheet_sources.yaml)) and wired `OntologyEngine.expand_rag_query()` before `ProductMatchingAgent`, flipping the Google DC coolant `CATALOG COVERAGE GAP` green with live Coriolis/Oval Wheel retrieval.
- [x] **G&A Sizing Authority & Domain Edge-Case Rules:** Encoded `GA_Engineering_Sizing` default vs. `Principal_Confirmation_Recommended` on low-confidence triggers, added `ENG-PHYS-04-VARIABLE-COMPOSITION` (variable ammonia quality), `ENG-STD-01-CALC-STANDARD-CHANGE` (revised BTU standards), balance-of-system buy-out detection (control valves, flow computers, coolant chemical analysis), and `GATE-COMM-PRINCIPAL-COFUND` (GM-Emerson load-sharing).
- [x] **Dual Clean PDFs + Phase A0 Tier-3 Redaction:** Fixed ReportLab XML escaping (`G&A;`) and Markdown rendering (`##`, `**`), removed `solution[:1000]` truncation, split Customer-Ready Draft PDF from Internal SI-OS Review Sheet PDF in [`app/services/pdf_proposal.py`](../app/services/pdf_proposal.py), and sealed Phase A0 Intake redaction in [`agents/orchestrator.py`](../agents/orchestrator.py).
- [x] **Executable Verification Scorecard & Audit Trail:** Added [`app/services/verification.py`](../app/services/verification.py) (`VER-01`..`VER-05`), [`app/services/audit_log.py`](../app/services/audit_log.py) (`data/quote_audit_log.csv` + `/api/quote/signoff`), dual PDF download buttons & GM sign-off form in [`main.py`](../main.py), and 11/11 passing automated tests ([`tests/test_ontology_day2.py`](../tests/test_ontology_day2.py) + [`tests/test_day3_verification.py`](../tests/test_day3_verification.py)).

### Next Up: Day 4 — Workflow Integration & Reusable Agent Skills
1. Wire real Excel ingestion & export (`RFQ-Reg.xlsx`, `Costing_Customer_YYYYMMDD.xlsx`, `Quotation-List_2026.xlsx`) into the SI-OS pipeline.
2. Package G&A's Ontology governance checks into reusable Agent Skills + define internal/customer AI disclosure norms.
3. **Skills Focus for Day 4:** `Integrate AI into workflows` + `Standardize reusable instructions` + `Write effective prompts` (AI Fluency) paired with `Disclose AI use` + `Experiment with AI approaches` (AI Thinking).
