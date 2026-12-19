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

## Full 28-Skill Mastery Map (13 of 28 Practiced)

### Family 1: AI Thinking (12 Skills)
- **Critical Reasoning**
  - [x] Frame the problem *(Day 1)*
  - [x] Think critically *(Day 2: Stress-tested Ontology with Jurong Island DC coolant RFQ)*
  - [x] Map system-wide effects *(Day 1)*
  - [x] Detect bias in AI output *(Day 2: Caught Magflow / single-brand RAG bias via physics & cross-principal guardrails)*
- **Judgment & Accountability**
  - [ ] Calibrate trust in AI *(Day 3: Measure RAG & pricing reliability across 5+ real RFQs)*
  - [x] Form independent judgments *(Day 1 & Day 2: Added Systems >=50% GP floor & routing)*
  - [ ] Weigh ethical impact *(Day 5: Governance, safety liability, fair commercial use)*
  - [ ] Own AI-assisted outcomes *(Day 3: Audit trail & human sign-off workflow)*
  - [ ] Disclose AI use *(Day 4: Internal & customer disclosure norms)*
- **Adaptive Learning**
  - [ ] Adapt to new AI capabilities *(Day 5: Model/tool evolution review)*
  - [ ] Experiment with AI approaches *(Day 4: Compare single-pass vs Context-Gate quoting)*
  - [x] Share effective AI practices *(Day 1–2: Anonymized LinkedIn/X build-in-public)*

### Family 2: AI Fluency (16 Skills)
- **Delegation**
  - [x] Break work into tasks *(Day 2: Decomposed RFQ-to-Quote into Human vs Deterministic Python vs LLM)*
  - [x] Judge what to delegate *(Day 2: Defined Systems/Projects routing, GM gates, and Tier 1/2/3 boundaries)*
  - [ ] Select AI tools and models *(Day 3: Deterministic Python vs local embeddings vs LLM tier selection)*
  - [ ] Define acceptance criteria *(Day 3: Executable quote verification rubric & regression suite)*
- **Instruction & Context**
  - [ ] Write effective prompts *(Day 3: Refine SolutionDesign & Proposal prompts for tiered options)*
  - [x] Supply relevant context *(Day 1–2)*
  - [x] Refine output through feedback *(Day 2: Iterated Context Gate from 4+6 to 7+10 real-world questions)*
  - [ ] Standardize reusable instructions *(Day 4: Package Ontology rules into reusable Agent Skills)*
- **Output Verification**
  - [x] Evaluate AI output *(Day 2: Inspected & upgraded verbatim Context Gate outputs on real test RFQ)*
  - [x] Check sources and facts *(Day 1 — continue Day 3 on datasheet citations)*
  - [ ] Review AI reasoning *(Day 3: Inspect agent sizing logic & skipped assumptions)*
  - [ ] Diagnose AI errors *(Day 3: Trace RAG/pricing mismatches to root cause)*
- **Agent & Workflow Operations**
  - [ ] Orchestrate multiple agents *(Day 5: Multi-department handoff: Sales -> Systems -> Service -> Finance)*
  - [ ] Integrate AI into workflows *(Day 4: Wire Streamlit UI + Excel ingestion for `RFQ-Reg.xlsx` & `Costing`)*
  - [ ] Intervene on agent drift *(Day 5: Weekly exception & drift review loop)*
  - [x] Protect data and privacy *(Day 1 designed; Day 2 enforced & proven via Spy-LLM test!)*

---

## Day 3 Progress — Live Dark Mode Cockpit, RAG/Pricing Hardening & Polite Crawler

### Shipped in Code
- [x] Surfaced `OntologyGovernanceReport` (native Dark Mode KPI cards for routing, GP floor, Tier 2/3 data isolation, and release status; physics quarantine alerts; catalog coverage gap banner; 7-point Outdoor Sales Brief Card; Engineering Clarifications; cross-sell & moats; watermarked draft PDF path) directly in [`main.py`](../main.py) + [`.streamlit/config.toml`](../.streamlit/config.toml).
- [x] Hardened RAG & Pricing: added fast cached stopword-filtered keyword-search fallback in [`app/services/rag.py`](../app/services/rag.py), fixed `PD8-*` / `PROTEX-MAX` code collisions and non-product doc filtering, added pre-pricing physics SKU quarantine + catalog coverage gap detection in [`app/services/ontology_engine.py`](../app/services/ontology_engine.py), and enforced zero-as-TBD & deduplication in [`app/services/pricing.py`](../app/services/pricing.py) (verified in [`tests/test_ontology_day2.py`](../tests/test_ontology_day2.py)).
- [x] Added polite, resumable async crawler [`scripts/crawl_ga_home_datasheets.py`](../scripts/crawl_ga_home_datasheets.py) with depth cap, loop protection, checkpointing, and rate-limit circuit breaker.

### Remaining for Day 3
1. Add a **Datasheet Citation & Verification Harness** (`VER-01` through `VER-05`) that checks whether every recommended SKU has real datasheet evidence and zero hallucinated specs.
2. Close key datasheet catalog gaps (Coriolis / Oval Wheel / Siemens SITRANS) and add a one-click PDF download button in [`main.py`](../main.py).
3. **Skills Focus for Day 3:** `Define acceptance criteria` + `Review AI reasoning` + `Diagnose AI errors` (AI Fluency) paired with `Calibrate trust in AI` + `Own AI-assisted outcomes` (AI Thinking).
