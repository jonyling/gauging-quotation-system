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

### Today's Upgraded JTBD Task Statement
> *"Map G&A's 6-function operating model, Excel handoffs, verified strategic moats, and RFQ-to-Quote governance rules into a machine-readable v1 Ontology so AI agents solve context-blind over-specification while protecting principal cost data."*

---

## Full 28-Skill Mastery Map

### Family 1: AI Thinking (12 Skills)
- **Critical Reasoning**
  - [x] Frame the problem *(Day 1)*
  - [ ] Think critically *(Day 2: Stress-test Ontology against 3 real/realistic RFQs)*
  - [x] Map system-wide effects *(Day 1)*
  - [ ] Detect bias in AI output *(Day 2: Spot "most convenient" / "over-spec" bias in RAG matching)*
- **Judgment & Accountability**
  - [ ] Calibrate trust in AI *(Day 3: Measure RAG & pricing reliability on test RFQs)*
  - [x] Form independent judgments *(Day 1)*
  - [ ] Weigh ethical impact *(Day 5: Governance, safety liability, fair commercial use)*
  - [ ] Own AI-assisted outcomes *(Day 3: Sign-off workflow & audit trail)*
  - [ ] Disclose AI use *(Day 4: Internal & customer disclosure norms)*
- **Adaptive Learning**
  - [ ] Adapt to new AI capabilities *(Day 5: Model/tool evolution review)*
  - [ ] Experiment with AI approaches *(Day 4: Compare single-pass vs Context-Gate quoting)*
  - [ ] Share effective AI practices *(Ongoing: Daily LinkedIn/X build-in-public + future team playbook)*

### Family 2: AI Fluency (16 Skills)
- **Delegation**
  - [ ] Break work into tasks *(Day 2: Decompose RFQ-to-Quote into human vs agent steps)*
  - [ ] Judge what to delegate *(Day 2: Decide Outdoor Sales vs Indoor Sales vs Agent vs GM autonomy)*
  - [ ] Select AI tools and models *(Day 3: Deterministic Python for Tier 3 pricing vs LLM for context/narrative)*
  - [ ] Define acceptance criteria *(Day 3: Executable pytest/eval harness for quotes)*
- **Instruction & Context**
  - [ ] Write effective prompts *(Day 2: Context-Gate & Outdoor Sales Brief Card prompts)*
  - [x] Supply relevant context *(Day 1)*
  - [ ] Refine output through feedback *(Day 2–3: Multi-turn steering on real RFQs)*
  - [ ] Standardize reusable instructions *(Day 4: Turn ontology rules into reusable Agent Skills)*
- **Output Verification**
  - [ ] Evaluate AI output *(Day 2: Audit generated quotes against acceptance criteria)*
  - [x] Check sources and facts *(Day 1 — continue Day 3 on datasheet citations)*
  - [ ] Review AI reasoning *(Day 3: Inspect agent sizing logic & skipped assumptions)*
  - [ ] Diagnose AI errors *(Day 3: Trace RAG/pricing mismatches to root cause)*
- **Agent & Workflow Operations**
  - [ ] Orchestrate multiple agents *(Day 5: Connect Intake → Context Gate → Sizing → Local Costing → GM Gate → Proposal)*
  - [ ] Integrate AI into workflows *(Day 4: Wire Ontology directly into `gauging-quotation-system`)*
  - [ ] Intervene on agent drift *(Day 5: Weekly exception & drift review loop)*
  - [x] Protect data and privacy *(Day 1 — enforce in code on Day 2)*

---

## Up Next — Day 2 Plan
**Build:** Wire `ontology/` directly into [`gauging-quotation-system`](../README.md):
1. Enforce the **Tier 2/Tier 3 Data Isolation fix** in `agents/pricing_agent.py` & `agents/orchestrator.py` (strip costs/margins before LLM calls).
2. Add the **Context Completeness Gate** + **Outdoor Sales Brief Card** + **GM Approval Gate (<25% GP or Large System)** + **Cross-Sell Pillar Detector** into the quotation pipeline.
3. **Skills Focus for Day 2:** `Break work into tasks` + `Judge what to delegate` (AI Fluency) paired with `Think critically` + `Detect bias in AI output` (AI Thinking).
