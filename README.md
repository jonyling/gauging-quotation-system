# Gauging SI-OS — AI-Governed Quotation & Proposal System

**Gauging & Automation Pte Ltd (Singapore)** — an **Ontology-governed Systems Integrator Operating System (SI-OS)** for the RFQ-to-Quote workflow. It turns messy customer RFQs into physics-checked, datasheet-backed product recommendations, deterministic local costing with strict Tier 2/3 data isolation, commercial/engineering governance gates, and customer-ready draft proposals (plus watermarked draft PDFs).

> **Status: Active pilot / v1.0 SI-OS Ontology wired end-to-end** — Deterministic governance, Tier 2/3 LLM isolation, pre-pricing engineering physics quarantine, 7+10 Context Completeness Gate, Dark Mode SI-OS Governance Cockpit, fast keyword-fallback RAG, and a polite resumable datasheet crawler are live. Product catalog and pricing still use auto-extracted / pseudo data pending per-principal curation (starting with Siemens) and real distributor Excel price books.

**Repository:** [github.com/jonyling/gauging-sios](https://github.com/jonyling/gauging-sios)

---

## Problem & SI-OS design philosophy

Audit of real day-to-day distributor quoting revealed that the bottleneck is **not typing speed** — it is **missing commercial and application context causing over-specification, biased SKU selection, and mispricing**:

1. **Context Blindness → "Most Technically Convenient" Quoting:** Without project or customer context, quoting defaults to the easiest-to-find SKU instead of the best multi-principal technical/commercial fit.
2. **Outdoor–Indoor Handoff Gap → Blind Standard Pricing:** Standard markups are applied without structured Outdoor Sales input on tender stage, competitive posture, channel history, or end-user AVL.
3. **Defensive Over-Engineering → "Most Technically Safe" Quoting:** When fluid or process details are missing, engineers defensively spec the most expensive instrument — hurting win rates.
4. **Principal Cost Confidentiality:** Principal net buy prices, standard discounts (Tier 2), and special project discounts (Tier 3) must **never** leak into external LLM prompts or customer-facing outputs.

**SI-OS Rule:** *Never automate a broken habit.* Deterministic Python rules backed by a machine-readable organizational ontology (`ontology/*.yaml`) govern every quote **before** any external LLM writes a solution design or proposal.

---

## What works today

| Capability | Status | Key Implementation |
|------------|--------|--------------------|
| **Dark Mode SI-OS Governance Cockpit** (Streamlit) | Working | `main.py`, `.streamlit/config.toml` — native bordered KPI cards, SI-OS Commercial Context sidebar, physics & catalog-gap alerts, Outdoor Sales Brief Card, Engineering Clarifications |
| **Ontology Governance Engine** (deterministic) | Working | `app/services/ontology_engine.py`, `ontology/*.yaml` — Systems (`>=50% GP`) vs Standard (`>=25% GP`) routing, GM gates, release blocking |
| **Hard Tier 1 / 2 / 3 Data Isolation** | Working & tested | `OntologyEngine.sanitize_context_for_llm()` strips buy cost, list price, discounts, and GP% before LLM calls; Tier 3 GP% hidden from response metadata |
| **Pre-Pricing Physics Quarantine & Gap Detection** | Working & tested | Excludes invalid technologies before pricing (`ENG-PHYS-01` low-conductivity Magflow, `ENG-PHYS-02` viscous Turbine/Vortex, `ENG-PHYS-03` pre-pump NPSH) and flags catalog coverage gaps (e.g. missing Coriolis / Oval Wheel datasheets) |
| **7+10 Context Completeness Gate** | Working & tested | Generates a 7-point Outdoor Sales Brief Card + up to 10 Engineering Clarifications (MSDS, P/T, Ex/SIL, viscosity, conductivity, NPSHa, BCA Green Mark, yearly calibration/AMC, BMS/PLC protocol, accuracy) |
| **Strategic Cross-Sell & Verified Moats** | Working | Maps RFQs to 4 growth pillars (DC Liquid Cooling/BTU Audits, Green Fuels/Tank Safety, Carbon MRV & NEA Nucleonic Desk, Brownfield IIoT) & 4 verified G&A moats |
| **RAG over 500+ GA-hosted datasheets** | Working | `app/services/rag.py` — local `sentence-transformers` embeddings (`all-MiniLM-L6-v2`) with **fast cached stopword-filtered keyword-search fallback**, non-product doc filtering, and clean SKU extraction |
| **Deterministic Local Pricing (TBD-safe)** | Working (demo data) | `app/services/pricing.py` — loads CSV/Excel from `data/price_lists/`, converts zero prices to `TBD`, deduplicates SKUs, prevents prefix price borrowing |
| **Watermarked Draft Proposal PDFs** | Working | `app/services/pdf_proposal.py` (ReportLab) — stamps red `INTERNAL DRAFT — DO NOT SEND TO CUSTOMER` banner whenever `release_blocked=true` |
| **Polite Resumable Datasheet Crawler** | Working | `scripts/crawl_ga_home_datasheets.py` — async crawler with depth cap, loop protection, checkpointing, rate-limit circuit breaker, magic-byte PDF check, and `.txt` extraction |
| **xAI Grok 4.3 Integration** | Working (optional) | `app/services/llm.py` — set `XAI_API_KEY` for LLM intake/design/proposal; rule-based & deterministic fallbacks run without a key |
| **Hermes Agent Bridge** | Optional | `agents/hermes_bridge.py`, `config/hermes.yaml` — not required for default operation |

### Example demo RFQs

**1. Messy Systems & Physics Stress-Test RFQ (Data Centre / Jurong Island):**
> For the new Google datacentre project on Jurong Island, there is a requirement for a flowmetering system for a coolant which technical details are not confirmed yet. The only things we know is that it's a new coolant product which has low conductivity, and might be rather viscous. It would be located just before the pumping station.

*Triggers:* Project Management / Systems routing (`>=50% GP`), all 3 physics guardrails + Magflow quarantine, Catalog Coverage Gap alert (no Coriolis / Oval Wheel datasheet in local KB), 7-point Outdoor Sales Brief Card + 10 Engineering Clarifications, Data Centre Cooling Audit cross-sell + Jurong Island/BCA moats, GM approval gates, and `INTERNAL DRAFT` PDF watermark.

**2. Standard Instrumentation Supply RFQ:**
> Need 2× pressure transmitters, 0–10 bar, 4–20 mA, Zone 2. Also a flow totalizer with LCD for skid metering.

**3. High-Hazard Tank / FPSO RFQ:**
> De-watering system for 25 tanks on an FPSO — please quote.

---

## Architecture

```mermaid
flowchart TD
    UI["Streamlit Dark Mode Cockpit (main.py)"] --> API["FastAPI Backend (app/main.py)"]
    API --> ORCH["QuoteOrchestrator (agents/orchestrator.py)"]

    ORCH --> A1["1. RequirementsIntakeAgent (Grok 4.3 or rules)"]
    A1 --> A2["2. ProductMatchingAgent (RAG embeddings / cached keyword fallback)"]
    A2 --> PQ["3. Pre-Pricing Physics Quarantine (OntologyEngine)"]
    PQ --> A3["4. PricingAgent — Local Deterministic Costing (Tier 2 / Tier 3)"]
    A3 --> GOV["5. OntologyEngine Governance (Routing, GP Floors, 7+10 Context Gate, Cross-Sell, GM Gates)"]

    GOV --> BARRIER{"Tier 2/3 Sanitization Barrier (strip cost, list, discount, GP%)"}
    BARRIER -->|Tier 1 Customer-Safe Only| A4["6. SolutionDesignAgent (Grok 4.3 or template)"]
    A4 -->|Tier 1 Customer-Safe Only| A5["7. ProposalGeneratorAgent (Grok 4.3 or template)"]
    A5 --> PDF["8. ReportLab PDF (Red INTERNAL DRAFT watermark if release_blocked)"]

    DS[("data/datasheets/ (503 PDFs + 468 .txt)")] -.-> A2
    PL[("data/price_lists/ (CSV / Excel)")] -.-> A3
    ONT[("ontology/*.yaml")] -.-> PQ
    ONT -.-> GOV
    PDF --> OUT[("data/proposals/*.pdf")]
```

| Layer | Technology |
|-------|------------|
| UI | Streamlit (Dark Mode Governance Cockpit via `.streamlit/config.toml`) |
| API | FastAPI + Pydantic v2 |
| Governance | Deterministic Python `OntologyEngine` backed by `ontology/*.yaml` |
| LLM | xAI Grok 4.3 via OpenAI-compatible SDK (`XAI_API_KEY` optional) |
| RAG | `sentence-transformers` (`all-MiniLM-L6-v2`) + local vector index + fast cached keyword fallback |
| Pricing | Pandas CSV/Excel loader (`data/price_lists/`) — strictly local, never sent to LLM |
| PDF | ReportLab A4 generator with governance release-block watermarking |
| Agents | Sequential pipeline in `agents/` (Hermes optional) |

---

## Quick start

### 1. Environment

```bash
git clone https://github.com/jonyling/gauging-sios.git
cd gauging-sios
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> **Note:** `sentence-transformers` is recommended for semantic embeddings, but if it is unavailable or the vector index is stale, `RAGService` automatically falls back to a fast stopword-filtered keyword search over extracted `.txt` datasheets.

### 2. Configuration

```bash
cp .env.example .env        # PowerShell: copy .env.example .env
```

Set `XAI_API_KEY` from [xAI Console](https://console.x.ai/) for richer intake, solution design, and proposal narrative. Without it, rule-based intake, local RAG, deterministic pricing, and the full SI-OS Ontology governance layer still run end-to-end.

### 3. Start backend (terminal 1)

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
# Or on Windows PowerShell:
# .\scripts\run_api.ps1
```

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

### 4. Start UI (terminal 2)

```bash
streamlit run main.py
```

Open `http://localhost:8501` — the sidebar shows **API connected**, RAG index status (indexed chunk count or stale-index keyword-fallback warning), and **SI-OS Commercial Context** toggles.

### 5. Run verification tests

```bash
python -m unittest discover -s tests -v
```

`tests/test_ontology_day2.py` verifies:
- End-to-end messy Data Centre RFQ (Systems `>=50% GP` routing, all 3 physics alerts + pre-pricing `MAG-5100W` quarantine, Catalog Coverage Gap detection, 7+10 Context Gate, cross-sell/moats, GM gates, PDF watermark)
- **Spy-LLM Security Proof** confirming zero Tier 2/3 buy costs, discounts, or GP% ever reach external LLM prompts
- Standard Supply `<25% GP` GM escalation (`GATE-COMM-GP25`)
- Special Project / Special Discount automatic `Tier_3_Restricted_Executive` elevation + GM gate + GP% metadata suppression
- RAG SKU extraction (`PD8-6000` / `PD8-6001` / `PD8-6100`) & non-product filtering (`API 2350`, wiring diagrams)
- `PricingService` zero-as-TBD conversion, deduplication, and no prefix price borrowing

---

## Data pipeline (maintainers)

Current repository data snapshot:
- **`data/datasheets/`**: 503 PDFs + 468 extracted `.txt` companions + 1 `.md` (478 filtered/deduplicated product datasheets via `/api/health`; 37,789 chunks in last vector build metadata)
- **`data/products/`**: 883 extracted catalog rows (680 marked `sellable=True`)
- **`data/price_lists/`**: `ga_pseudo_list_prices_2026.csv` (883 rows, 680 priced), `pseudo_catalog_2026.csv` (15 rows), `sample_prices.csv` (3 rows)

| Task | Command |
|------|---------|
| Polite resumable crawl of `gauging.com.sg/home` (recommended) | `python scripts/crawl_ga_home_datasheets.py` (supports `--download-only`, `--concurrency 2 --delay 0.4 --max-depth 3`) |
| Standard harvest via `DatasheetHarvestAgent` | `python scripts/harvest_datasheets.py` (or `--discover-only`) |
| Consolidate legacy folders into `data/datasheets/` | `python scripts/consolidate_datasheets.py` |
| Copy seed extracts from `gauging-datasheets/` | `python scripts/seed_datasheets.py` |
| Rebuild RAG vector index | `python scripts/rebuild_rag.py` (or `python scripts/check_rag.py` to test search) |
| Build product catalog CSV/JSON | `python scripts/build_product_catalog.py` |
| Generate pseudo list prices | `python scripts/generate_pseudo_prices.py` |
| Quick probe of GA PDF links | `python scripts/probe_ga_links.py` |

See [`docs/DATA_AND_PROPOSAL_SETUP.md`](docs/DATA_AND_PROPOSAL_SETUP.md) for the full data, pricing, and PDF guide, and [`siemens_brand_knowledge.md`](siemens_brand_knowledge.md) for the human-curated brand template.

---

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Service info and doc links |
| `GET` | `/api/health` | Service status, LLM/Hermes flags, datasheet & price-list counts, `rag_index_stale`, `rag_chunks_indexed` |
| `POST` | `/api/quote/draft` | Run full SI-OS ontology-governed quote pipeline (accepts optional SI-OS context fields, returns `governance_report`, `line_items`, `pdf_path`) |
| `POST` | `/api/rag/reindex` | Force rebuild of vector index from `data/datasheets/` |
| `GET` | `/api/products/search?q=&top_k=5` | Semantic / keyword-fallback datasheet search |
| `GET` | `/api/products/catalog?q=&sellable_only=true&limit=100` | Query generated product-code catalog |
| `GET` | `/api/datasheets/discover` | Discover PDF URLs on GA site + seed config (no download) |
| `POST` | `/api/datasheets/harvest` | Download datasheets from GA site into `data/datasheets/` (`extract_text`, `skip_existing`, `reindex`) |
| `POST` | `/api/datasheets/reindex-only` | Force rebuild of RAG vector index (used by Streamlit sidebar button) |

---

## Project layout

```text
├── main.py                           # Streamlit Dark Mode SI-OS Governance Cockpit
├── .streamlit/config.toml            # Dark mode theme configuration
├── app/
│   ├── main.py                       # FastAPI entry point & startup RAG warmup
│   ├── api/routes/                   # quote.py (/api/quote, /api/health, /api/products) & datasheets.py
│   ├── core/                         # config.py (Settings), dependencies.py
│   ├── models/schemas.py             # Pydantic request/response & OntologyGovernanceReport contracts
│   └── services/
│       ├── ontology_engine.py        # Deterministic SI-OS routing, physics, Context Gate, Tier 2/3 isolation
│       ├── rag.py                    # Local embeddings + fast cached keyword fallback
│       ├── pricing.py                # Local CSV/Excel pricing loader (TBD-safe, deduplicated)
│       ├── pdf_proposal.py           # ReportLab A4 generator with INTERNAL DRAFT watermarking
│       ├── datasheet_harvester.py    # Site discovery + PDF downloader
│       └── llm.py                    # xAI Grok OpenAI-compatible wrapper
├── agents/                           # orchestrator, intake, product_matching, pricing, design, proposal, harvest, hermes_bridge
├── ontology/
│   ├── 00_company_operating_skeleton.md  # Org roles, Excel systems of record, moats, growth pillars
│   ├── 01_entities_and_relationships.yaml # Machine-readable Layer 1–3 SI-OS ontology schema
│   ├── 02_governance_and_rules.yaml      # Data tiers, routing, GM gates, physics guardrails, VER-01..05 criteria
│   └── 03_durable_skills_tracker.md      # AI Durable Skills progress & build log
├── config/
│   ├── datasheet_sources.yaml        # GA crawl settings, seed URLs, principal portal hints
│   └── hermes.yaml                   # Optional Hermes Agent configuration
├── data/
│   ├── datasheets/                   # Canonical RAG source (503 PDFs + 468 .txt + 1 .md)
│   ├── products/                     # product_catalog.csv / .json (883 rows)
│   ├── price_lists/                  # Pseudo/real CSV & Excel price books
│   ├── proposals/                    # Generated PDFs (gitignored)
│   └── vector_store/                 # Embedding index (index.json gitignored; metadata.json tracked)
├── docs/DATA_AND_PROPOSAL_SETUP.md   # Detailed data pipeline, pricing & PDF guide
├── scripts/                          # Crawler, harvester, consolidator, RAG, catalog & price scripts
├── tests/test_ontology_day2.py       # Unit & security isolation verification suite
├── gauging-datasheets/               # Seed extracts + brand/category reference index
├── siemens_brand_knowledge.md        # Human-curated Siemens brand template (in progress)
└── SENIOR_CODING_GUIDELINES.md       # Engineering & robustness guidelines
```

---

## Known limitations & honest scope

- **Catalog coverage gaps:** Local datasheets harvested from `gauging.com.sg` currently under-represent key principal lines (notably Siemens SITRANS FC Coriolis and Bopp & Reuther Oval Wheel meters). The `OntologyEngine` explicitly surfaces a `CATALOG COVERAGE GAP` alert rather than silently substituting an invalid SKU.
- **Pseudo pricing & auto-extracted SKUs:** `ga_pseudo_list_prices_2026.csv` and `product_catalog.csv` are generated for pilot/demo use; realistic quoting requires per-principal curation (Siemens first) and real Excel price books (`{Principal}-PL-{YYYY}.xlsx`).
- **Verification harness (`VER-01`–`VER-05`):** Acceptance criteria are defined in `ontology/02_governance_and_rules.yaml`; automated datasheet-citation verification and PDF download button in Streamlit are next up.
- **Not yet production-hardened:** User authentication/RBAC for Tier 3 views, persistent audit log database, live Excel (`RFQ-Reg.xlsx` / `Costing_Customer_YYYYMMDD.xlsx` / `Quotation-List_2026.xlsx`) sync, and formal GM sign-off workflow are planned for later phases.

---

## Roadmap

1. **Datasheet Citation & Verification Harness (`VER-01`–`VER-05`)** — automated checks that every proposed SKU cites real datasheet evidence with zero hallucinated specs
2. **Close Catalog Coverage Gaps** — add principal datasheets for Coriolis / Oval Wheel / Siemens SITRANS portfolios + complete `siemens_brand_knowledge.md`
3. **Real Excel Integration** — ingest real `{Principal}-PL-{YYYY}.xlsx` price books and wire `RFQ-Reg.xlsx` / `Costing_Customer_YYYYMMDD.xlsx` / `Quotation-List_2026.xlsx` handoffs
4. **Branded PDF & Direct Download** — add GA logo, T&Cs, validity block, and one-click PDF download button in Streamlit
5. **Role-Based Access & GM Sign-Off Workflow** — enforce Tier 3 isolation at the UI/auth layer and record explicit GM approval audit trails

---

## Security & data governance

- **Never commit `.env` or API keys** (see `.gitignore`). Rotate keys immediately if exposed.
- **Tier 2/3 Cost Isolation:** Buy costs, distributor discounts, special project discounts, and GP% are calculated locally in Python and stripped by `OntologyEngine.sanitize_context_for_llm()` before any external LLM prompt is constructed.

---

## License

Internal use — **Gauging & Automation Pte Ltd**.
