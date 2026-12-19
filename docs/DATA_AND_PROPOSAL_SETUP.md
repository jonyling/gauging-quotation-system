# Data, Pricing & PDF Setup Guide

How the **Gauging SI-OS** (`gauging-sios`) datasheet knowledge base, deterministic local pricing, and watermarked PDF proposal pipeline work today — and how to move from pilot/pseudo data to curated production data.

## Current state (pilot snapshot)

| Asset | Location | Current Repo State |
|-------|----------|--------------------|
| Canonical datasheets (RAG source) | `data/datasheets/` | 503 PDFs + 468 extracted `.txt` companions + 1 `.md` (478 filtered/deduplicated product datasheets via `/api/health`) |
| Seed reference & brand index | `gauging-datasheets/` | `00_INDEX_Brands_and_Categories.md` + 2 seed extracts (`SUP-P300`, `PD6928`) |
| Auto-extracted product catalog | `data/products/product_catalog.{csv,json}` | 883 rows (680 marked `sellable=True`) |
| Pseudo price lists | `data/price_lists/` | `ga_pseudo_list_prices_2026.csv` (883 rows, 680 priced), `pseudo_catalog_2026.csv` (15 rows), `sample_prices.csv` (3 rows) |
| Vector store | `data/vector_store/` | `metadata.json` tracked (37,789 chunks); `index.json` gitignored and auto-built on API startup |
| Governance ontology | `ontology/` | `00_company_operating_skeleton.md`, `01_entities_and_relationships.yaml`, `02_governance_and_rules.yaml`, `03_durable_skills_tracker.md` |
| PDF proposals | `data/proposals/` | Created locally when `generate_pdf: true` (gitignored) |

The **SI-OS pipeline works end-to-end** today. Quoting accuracy and commercial readiness improve as you add missing principal datasheets (e.g., Siemens SITRANS FC Coriolis, Bopp & Reuther Oval Wheel) and replace pseudo CSVs with real distributor price books.

---

## 1. Datasheets (RAG knowledge base)

### How `RAGService` indexes and searches

1. Recursively scans `.txt`, `.md`, and `.pdf` under `data/datasheets/`.
2. **Non-product filtering:** Automatically skips index files (`00_INDEX*`, `INDEX_*`), standards guides (`API 2350`), ATEX certificates, Declarations of Conformity, wiring diagrams, brochures, comparisons, and application notes (`RAGService._NON_PRODUCT_MARKERS`).
3. **Companion deduplication:** Keeps `.pdf` files in `data/datasheets/` for audit/reference, but indexes the extracted `.txt`/`.md` companion instead of re-parsing the binary PDF whenever both exist.
4. **SKU extraction:** Strips leading GA attachment timestamps (`^\d{10,}_`) and extracts structured model codes (`SUP-*`, `PD8-6000`/`PD8-6001`, `PD6928`, `SITRANS-*`, `GS*-EX`, `CZLB*`, `IDOIL-*`, `IDSET-*`, `LABCOM*`, etc.) so sibling models don't collide.
5. **Chunking & local embeddings:** Chunks text (600 chars, 120-char overlap), embeds with `sentence-transformers/all-MiniLM-L6-v2`, and writes `data/vector_store/index.json` + `metadata.json`.
6. **Fast cached keyword fallback:** If `sentence-transformers` is not installed or the vector index is stale/empty, `RAGService._keyword_fallback()` automatically runs a fast, cached, stopword-filtered, title-boosted keyword search over extracted `.txt`/`.md` files (skipping unextracted binary PDFs to avoid stalls).

### Automated harvest (Gauging website)

#### Option A — Polite, resumable async crawler (recommended for full GA crawl)

`scripts/crawl_ga_home_datasheets.py` crawls `https://www.gauging.com.sg/home`, `site-map`, `brand.php`, and `product.php` with built-in safeguards:

- Strict `max_depth` and repeated-segment path-loop protection
- Polite concurrency (default `2`) + per-request delay (default `0.35s`)
- Checkpoints discovered URLs to `data/discovered_pdf_urls.json` every 100 pages (resumable via `--download-only`)
- Rate-limit circuit breaker that aborts cleanly on consecutive connection timeouts
- Validates `%PDF-` magic bytes and extracts `.txt` companions directly into `data/datasheets/`

```bash
python scripts/crawl_ga_home_datasheets.py
# Resume downloading from checkpoint without re-crawling:
python scripts/crawl_ga_home_datasheets.py --download-only
# Custom politeness / depth limits:
python scripts/crawl_ga_home_datasheets.py --concurrency 2 --delay 0.4 --max-depth 3
```

#### Option B — `DatasheetHarvestAgent` CLI / API / Streamlit button

```bash
python scripts/harvest_datasheets.py
# Discover PDF URLs without downloading:
python scripts/harvest_datasheets.py --discover-only
```

- API: `GET /api/datasheets/discover` and `POST /api/datasheets/harvest`
- Streamlit sidebar: **Download datasheets (Gauging site)**

Downloads land directly in `data/datasheets/` alongside their extracted `.txt` companions (if migrating legacy folders from older runs, run `python scripts/consolidate_datasheets.py`).

Crawl settings and seed PDFs live in `config/datasheet_sources.yaml`:

```yaml
gauging:
  max_pages: null
  max_depth: 5
  request_delay_seconds: 0.15
```

**Principal websites** are not auto-spidered (logins, JavaScript, varying robots rules). Add direct principal PDF URLs under `principals.<name>.known_pdfs` in `config/datasheet_sources.yaml`.

### Adding principal datasheets manually

Many key principal PDFs (especially **Siemens SITRANS FC Coriolis**, **Bopp & Reuther Oval Wheel**, **Rosemount Tank Gauging**, and **Sensia**) are not hosted on `gauging.com.sg`. When an RFQ requires a measurement technology absent from the local library (such as Coriolis or Oval Wheel for low-conductivity / viscous coolants), `OntologyEngine.detect_catalog_coverage_gap()` explicitly raises a **`CATALOG COVERAGE GAP`** alert instead of substituting an unsuitable product.

Workflow to close coverage gaps:

1. **Source PDFs** from principal portals, partner share drives, or `gauging.com.sg` product pages.
2. **Place files** directly in `data/datasheets/` with a clear naming convention:
   ```text
   {PRODUCT_CODE}_{Short_Description}.pdf
   ```
   Examples: `SITRANS-FC430_Coriolis_Mass_Flowmeter.pdf`, `SITRANS-P320_Pressure_Transmitter.pdf`.
3. **Text-first option** (faster and cleaner for RAG & keyword fallback): extract or paste spec tables into a matching `.txt` or `.md` file in `data/datasheets/`.
4. **Optional seed copy** from staging folder `gauging-datasheets/`:
   ```bash
   python scripts/seed_datasheets.py
   ```
5. **Rebuild index** after adding files:
   - CLI: `python scripts/rebuild_rag.py` (or `python scripts/check_rag.py` to smoke-test search),
   - Streamlit sidebar → **Rebuild RAG index**, or
   - API: `POST http://127.0.0.1:8000/api/rag/reindex` (or `POST /api/datasheets/reindex-only`).

Use `gauging-datasheets/00_INDEX_Brands_and_Categories.md` and `siemens_brand_knowledge.md` to prioritize principal coverage.

---

## 2. Price lists (pseudo → real) & Tier 2/3 data isolation

### How `PricingService` works

`app/services/pricing.py` loads all `*.csv`, `*.xlsx`, and `*.xls` files in `data/price_lists/`.

Expected columns (case-insensitive, spaces normalized to `_`, aliases auto-mapped):

| Canonical Column | Aliases / Notes |
|------------------|-----------------|
| `product_code` | `part_no`, `part_number`, `sku`, `model` |
| `description` | Optional — falls back to datasheet title |
| `unit_price` | `price`, `sell_price` (preferred for quoting; falls back to `list_price`) |
| `list_price` | Optional — preserved separately (Tier 2 internal) |
| `cost_price` | Optional — used locally for gross margin calculation (Tier 2/3 internal) |
| `distributor_discount_pct` | Optional (Tier 2 internal) |
| `sell_markup_pct` | Optional (Tier 2 internal) |
| `gross_margin_pct` | Optional — `(sell - cost) / sell` |
| `currency` | Optional (default `SGD`) |

Safety behaviors enforced by `PricingService`:
- **Zero / non-positive prices → `TBD` (`None`):** Zero-priced rows (e.g., non-sellable documents) never quote `$0.00`.
- **Exact/normalized code match only:** Deduplicates repeated SKUs and does **not** borrow prices from sibling models via short prefix matching (e.g., `PD8-6001` will not borrow `PD8-6000`'s price).
- **Strict Tier 2/3 LLM isolation:** `PricingAgent` places `quote_total_cost`, `quote_total_list`, and `quote_gross_margin_pct` inside `internal_costing`. Before any external LLM agent runs, `OntologyEngine.sanitize_context_for_llm()` strips all cost, list price, discount, and GP% fields. When `is_special_project_discount=true`, the quote is elevated to `Tier_3_Restricted_Executive` and GP% is also omitted from API response metadata.

### Generating pseudo catalog & prices (pilot mode)

1. Build the product-code database from `data/datasheets/`:
   ```bash
   python scripts/build_product_catalog.py
   ```
   Outputs `data/products/product_catalog.csv` and `data/products/product_catalog.json` (exposed via `GET /api/products/catalog`).

2. Generate pseudo list/cost/sell prices for all catalog entries:
   ```bash
   python scripts/generate_pseudo_prices.py
   ```
   Writes `data/price_lists/ga_pseudo_list_prices_2026.csv` using the G&A margin model:
   - `list_price` (fictional SGD principal list)
   - `distributor_discount_pct` (default `35%` off list → `cost_price`)
   - `sell_markup_pct` (default `22%` on cost → `sell_price`)
   - `gross_margin_pct` (`(sell - cost) / sell`)

### Moving to real principal price books

Per `ontology/00_company_operating_skeleton.md` and `ontology/01_entities_and_relationships.yaml`:
- Follow the Excel naming pattern `{Principal}-PL-{YYYY}.xlsx` (e.g., `Siemens-PL-2026.xlsx`)
- Keep standard price books in **Tier 2 (Internal)** and isolate negotiated special project discounts in **Tier 3 (Restricted Executive — GM / Project Lead only)**
- Normalize product codes to match datasheet filenames and refresh quarterly

---

## 3. PDF proposals & governance watermarking

### What `app/services/pdf_proposal.py` generates

When `generate_pdf: true` (checked by default in Streamlit):

1. Runs the full SI-OS ontology-governed pipeline (intake → RAG → pre-pricing physics quarantine → deterministic local pricing → governance evaluation → Tier-1 sanitization barrier → solution design & proposal narrative).
2. Builds an **A4 PDF** with ReportLab containing only **Tier-1 customer-safe** data (zero buy costs, discounts, or GP%):
   - **Red `INTERNAL DRAFT` banner** at the top whenever `governance_report.release_blocked` is `true` (pending GM approval, missing context, critical physics alert, or catalog coverage gap)
   - Company header & website (from `.env`)
   - Proposal title, customer name, date
   - Solution summary
   - Line-item table (`Code`, `Description`, `Qty`, `Unit (SGD)`, `Line Total`, plus `Subtotal` when priced)
   - Customer-facing proposal narrative
3. Saves the file to `data/proposals/proposal_{Project}_{YYYYMMDD_HHMMSS}.pdf`.
4. Streamlit displays the saved local file path (`📄 Watermarked draft PDF saved locally: ...`).

### API usage (`POST /api/quote/draft`)

```json
POST /api/quote/draft
{
  "customer_name": "ABC Pte Ltd",
  "project_name": "Chilled Water Flowmetering System",
  "requirements_text": "Need flowmetering system for low-conductivity viscous coolant before the pumping station.",
  "quantity_hint": 2,
  "include_pricing": true,
  "generate_pdf": true,
  "industry_vertical": "Data_Centre",
  "outdoor_sales_briefed": false,
  "project_stage": "Unknown",
  "price_sensitivity": "Unknown",
  "is_systems_project": null,
  "is_special_project_discount": false
}
```

The JSON response includes `structured_requirements`, `matched_products` (surviving physics filter), `line_items`, `solution_summary`, `proposal_draft`, `subtotal`, `pdf_path`, `governance_report` (`OntologyGovernanceReport`), and `metadata`.

### PDF customization backlog

Future edits to `app/services/pdf_proposal.py` and `main.py`:
- Add G&A logo image, Terms & Conditions page, validity period, payment terms, and signature block
- Add a one-click `st.download_button` in `main.py` for generated PDFs

---

## 4. SI-OS agent & governance pipeline (reference)

```text
User RFQ (Streamlit Dark Mode Cockpit or API client)
    → POST /api/quote/draft
        → 1. RequirementsIntakeAgent (Grok 4.3 or rule-based fallback)
        → 2. ProductMatchingAgent (RAG embeddings or cached keyword fallback)
        → 3. Pre-Pricing Physics Quarantine (OntologyEngine removes invalid SKUs)
        → 4. PricingAgent (Local deterministic CSV/Excel costing — Tier 2/3)
        → 5. OntologyEngine Governance Evaluation
             • Routing: Project Management / Systems (>=50% GP) vs Indoor Sales (>=25% GP)
             • 7-point Outdoor Sales Brief Card + up to 10 Engineering Clarifications
             • Catalog Coverage Gap detection
             • Strategic Cross-Sell Pillars & Verified G&A Moats
             • Mandatory GM Approval Gates & release_blocked / PDF watermark decision
        → ══ HARD TIER 2/3 DATA ISOLATION BARRIER (sanitize_context_for_llm) ══
        → 6. SolutionDesignAgent (Tier 1 only — Grok 4.3 or template)
        → 7. ProposalGeneratorAgent (Tier 1 only — Grok 4.3 or template)
        → 8. ReportLab PDF (watermarked if release_blocked) when generate_pdf=true
    ← DraftQuoteResponse JSON (with governance_report + pdf_path)
```

Hermes Agent is **optional** (`HERMES_ENABLED=false` by default); default execution uses the sequential `QuoteOrchestrator` in `agents/orchestrator.py`.

---

## 5. Recommended next steps

1. **Close priority datasheet gaps:** Add principal PDFs/specs for Coriolis Mass Flow (Siemens SITRANS FC), Oval Wheel / PD meters (Bopp & Reuther), and Rosemount Tank Gauging into `data/datasheets/`, then re-run `scripts/rebuild_rag.py` and `scripts/build_product_catalog.py`.
2. **Complete Siemens tacit knowledge:** Fill in `siemens_brand_knowledge.md` as the gold-standard principal reference.
3. **Swap pseudo prices for real price books:** Replace `ga_pseudo_list_prices_2026.csv` / `pseudo_catalog_2026.csv` with curated `{Principal}-PL-{YYYY}.xlsx` files when approved internally.
4. **Build verification harness (`VER-01`–`VER-05`):** Enforce automated datasheet-citation checks and add a direct PDF download button in `main.py`.
5. **Run regression tests after every data/rule change:** `python -m unittest discover -s tests -v`.
