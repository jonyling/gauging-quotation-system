# Data & PDF Setup Guide

How to grow the quotation system from the current **demo** state to production use.

## Current state (demo)

| Asset | Location | Count today |
|-------|----------|-------------|
| Product text for RAG | `data/datasheets/` | 2 real extracts (SUP-P300, PD6928) + index copy |
| Brand catalog (reference) | `gauging-datasheets/00_INDEX_*.md` | 1 file (excluded from RAG product search) |
| Pseudo prices | `data/price_lists/sample_prices.csv` | 3 rows |
| Vector index | `data/vector_store/index.json` | Auto-built on API startup |
| PDF output | `data/proposals/` | Created when `generate_pdf: true` |

The **pipeline works end-to-end** with this small set. Accuracy and pricing improve as you add real datasheets and distributor price files.

---

## 1. Datasheets (RAG knowledge base)

### What the system does

1. Reads `.txt`, `.md`, `.pdf` under `data/datasheets/` (recursive).
2. Skips index-only files (`00_INDEX*`, `INDEX_*`).
3. Chunks text (~600 chars, overlap 120).
4. Embeds with `sentence-transformers/all-MiniLM-L6-v2`.
5. Stores index in `data/vector_store/index.json`.
6. On each quote, **Product Matching Agent** semantic-searches chunks and returns best product codes.

### Automated harvest (Gauging website)

A **Datasheet Harvest Agent** downloads PDFs GA hosts (mainly `/weblinks/` and `/attachment_files/`):

```powershell
python scripts/harvest_datasheets.py
# or discover only:
python scripts/harvest_datasheets.py --discover-only
```

API: `POST /api/datasheets/harvest` · Streamlit sidebar: **Download datasheets (Gauging site)**

PDF files land in `data/downloaded_pdf/`; text extracts copy to `data/datasheets/*.txt` for RAG.

Current crawl settings are in `config/datasheet_sources.yaml`:

```yaml
max_pages: null
max_depth: 5
```

**Principal websites** are not auto-spidered (login, JavaScript, varying robots rules). Add direct PDF links under `principals.<name>.known_pdfs` in `config/datasheet_sources.yaml`.

### What you need to add manually

Most manufacturer PDFs are **not** on the GA site. Recommended workflow:

1. **Source PDFs** from:
   - [gauging.com.sg](https://www.gauging.com.sg/) product pages
   - Principal sites (Siemens SITRANS, Emerson Rosemount, Precision Digital, Supmea, etc.)
   - Your existing email/share drives from principals

2. **Place files** in `data/datasheets/` with a clear naming convention:
   ```
   {PRODUCT_CODE}_{Short_Description}.pdf
   ```
   Examples: `SITRANS-P320_Pressure_Transmitter.pdf`, `PD6928_ProtEX_Flow_Totalizer.pdf`

3. **Text-first option** (often better for RAG): copy spec tables into `.txt` or `.md` (as done for SUP-P300 and PD6928 in `gauging-datasheets/`).

4. **Seed from staging folder**:
   ```powershell
   python scripts/seed_datasheets.py
   ```
   Copies from `gauging-datasheets/` → `data/datasheets/`.

5. **Rebuild index** after adding files:
   - Streamlit sidebar → **Rebuild RAG index**, or
   - `POST http://127.0.0.1:8000/api/rag/reindex`

### Scale target (suggested)

| Phase | Datasheets | Goal |
|-------|------------|------|
| MVP | 10–20 | Cover your top sellers per category |
| Production | 100+ | Most quoted SKUs across principals |
| Full KB | 500+ | Match GA catalog breadth |

Use `00_INDEX_Brands_and_Categories.md` as a checklist of brands/categories to prioritize.

---

## 2. Price lists (pseudo → real)

### What the system does

`PricingService` loads all `*.csv`, `*.xlsx`, `*.xls` in `data/price_lists/`.

Expected columns (aliases auto-mapped):

| Required | Aliases |
|----------|---------|
| `product_code` | part_no, sku, model |
| `description` | — |
| `unit_price` | price, list_price |
| `currency` | optional (default SGD) |

**Pricing Agent** looks up each RAG-matched `product_code`. Missing rows show **TBD** in UI/PDF.

### Pseudo / internal lists

First build the product-code database from the harvested datasheets:

```powershell
python scripts/build_product_catalog.py
```

This creates:

- `data/products/product_catalog.csv`
- `data/products/product_catalog.json`

The API exposes it at `GET /api/products/catalog`.

Generate list prices for **every datasheet** in the library:

```powershell
python scripts/generate_pseudo_prices.py
```

Creates `data/price_lists/ga_pseudo_list_prices_2026.csv` with:

| Column | Meaning |
|--------|---------|
| `list_price` | Principal list (SGD, fictional) |
| `distributor_discount_pct` | Default 35% off list → `cost_price` |
| `sell_markup_pct` | Default 22% on cost → `sell_price` |
| `gross_margin_pct` | `(sell − cost) / sell` on that line |

Quotes use **sell_price** as `unit_price`; Streamlit shows quote-level gross margin.

Re-run after adding datasheets. Replace with real principal Excel when available.

Replace with real distributor exports when available (often Excel from principals, confidential).

### Real price list tips

- One file per principal or one master CSV with a `brand` column
- Normalize product codes to match datasheet filenames
- Refresh quarterly; version files: `siemens_list_2026Q2.xlsx`

---

## 3. PDF proposals (required deliverable)

### What the system does

When `generate_pdf: true` (default in Streamlit):

1. All five agents run (intake → RAG → pricing → design → narrative).
2. `app/services/pdf_proposal.py` builds an **A4 PDF** with ReportLab:
   - Company header (from `.env`)
   - Customer, project, date
   - Solution summary
   - Line-item table (Code, Description, Qty, Unit, Line Total)
   - Subtotal (if prices found)
   - Proposal narrative (Grok-generated text)

3. File written to `data/proposals/proposal_{Project}_{timestamp}.pdf`

4. Streamlit shows path + **Download proposal PDF** button.

### Customization

Edit `pdf_proposal.py` to add:

- GA logo image
- Terms & conditions page
- Signature block
- Validity period, payment terms
- Multi-page BOM

### API usage

```json
POST /api/quote/draft
{
  "customer_name": "ABC Pte Ltd",
  "project_name": "Tank farm upgrade",
  "requirements_text": "...",
  "generate_pdf": true
}
```

Response includes `"pdf_path": "data/proposals/proposal_....pdf"`.

---

## 4. Agent pipeline (reference)

```
User RFQ (Streamlit)
    → POST /api/quote/draft
        → Requirements Intake (Grok 4.3 or rules)
        → Product Matching (RAG embeddings)
        → Pricing (CSV/Excel lookup)
        → Solution Design (Grok narrative + BOM)
        → Proposal Generator (Grok customer letter)
        → PDF (ReportLab) if generate_pdf
    ← JSON + pdf_path
```

Hermes Agent is **optional**; default is sequential orchestration in `agents/orchestrator.py`.

---

## 5. Recommended next steps

1. Download / extract 10 priority datasheets per `00_INDEX` categories.
2. Expand `data/price_lists/pseudo_catalog.csv` to match those SKUs.
3. Rebuild RAG index.
4. Run test RFQs; verify PDF download.
5. Swap pseudo prices for real principal lists when approved internally.
