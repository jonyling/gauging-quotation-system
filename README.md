# IA Distributor Proposal System

**Gauging & Automation (Singapore)** — internal AI-assisted quotation tool that turns customer RFQs into datasheet-backed product recommendations, draft line items, and proposal documents.

> **Status: MVP / pilot** — End-to-end flow works (RFQ → RAG → pricing → draft proposal/PDF). Product catalog and pricing are partly automated and need human curation per brand (starting with Siemens). Suitable for project pitch and iterative development.

**Repository:** [github.com/jonyling/gauging-quotation-system](https://github.com/jonyling/gauging-quotation-system)

---

## Problem & value

Distributor sales engineers spend significant time on:

- Matching RFQs to the right instruments across many principals (Siemens, Rosemount, Supmea, Precision Digital, etc.)
- Finding specs in scattered PDF datasheets
- Building BOMs and commercial proposals

This system aims to **accelerate the first draft**: structured intake, semantic search over a local datasheet library, pseudo/real pricing, and a customer-ready proposal narrative (plus optional PDF).

---

## What works today (demo-ready)

| Capability | Status |
|------------|--------|
| Chat-style RFQ intake (Streamlit) | Working |
| Multi-agent pipeline (FastAPI) | Working |
| RAG over ~500+ GA-hosted datasheets | Working |
| Product code catalog (auto-extracted) | Working — needs brand curation |
| Pseudo list prices + margin model | Working — demo data |
| Draft proposal text + PDF | Working |
| Datasheet harvest from gauging.com.sg | Working |
| Grok 4.3 via xAI | Working (optional `XAI_API_KEY`) |
| Hermes Agent | Optional — not required for demo |

**Example demo RFQ**

> Need 2× pressure transmitters, 0–10 bar, 4–20 mA, Zone 2. Also a flow totalizer with LCD for skid metering.

Or (tank / FPSO):

> De-watering system for 25 tanks on an FPSO — please quote.

---

## Architecture

```mermaid
flowchart LR
    UI[Streamlit] --> API[FastAPI]
    API --> ORCH[QuoteOrchestrator]
    ORCH --> A1[Intake]
    ORCH --> A2[RAG Match]
    ORCH --> A3[Pricing]
    ORCH --> A4[Solution Design]
    ORCH --> A5[Proposal]
    A2 --> DS[(data/datasheets)]
    A3 --> PL[(data/price_lists)]
    A5 --> PDF[(data/proposals)]
```

| Layer | Tech |
|-------|------|
| UI | Streamlit |
| API | FastAPI |
| LLM | xAI Grok 4.3 (OpenAI-compatible client) |
| RAG | sentence-transformers + local vector index |
| PDF | ReportLab |
| Agents | Sequential pipeline in `agents/` (Hermes optional) |

---

## Quick start

### 1. Environment

```powershell
cd gauging-quotation-system
conda activate nvidia_project   # or your venv
pip install -r requirements.txt
```

### 2. Configuration

```powershell
copy .env.example .env
```

Set `XAI_API_KEY` from [xAI Console](https://console.x.ai/) for richer intake and proposal text. Without it, rule-based intake and local RAG still run.

### 3. Start backend (terminal 1)

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API docs: http://127.0.0.1:8000/docs

### 4. Start UI (terminal 2)

```powershell
streamlit run main.py
```

Open http://localhost:8501 — sidebar should show **API connected** and RAG chunk count.

---

## Data pipeline (maintainers)

| Step | Command |
|------|---------|
| Harvest datasheets from GA website | `python scripts/harvest_datasheets.py` |
| Consolidate into `data/datasheets/` | `python scripts/consolidate_datasheets.py` |
| Rebuild RAG index | `python scripts/rebuild_rag.py` |
| Build product catalog | `python scripts/build_product_catalog.py` |
| Generate pseudo prices | `python scripts/generate_pseudo_prices.py` |

Brand knowledge (human + interview): see `siemens_brand_knowledge.md` as the Siemens template.

---

## API (selected)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Service + RAG status |
| POST | `/api/quote/draft` | Full quote pipeline |
| POST | `/api/rag/reindex` | Rebuild embeddings |
| GET | `/api/products/search?q=` | Semantic search |
| GET | `/api/products/catalog` | Product-code database |
| POST | `/api/datasheets/harvest` | Crawl GA site for PDFs |

---

## Project layout

```
├── main.py                      # Streamlit UI
├── app/                         # FastAPI, services, models
├── agents/                      # Intake, RAG, pricing, design, proposal
├── config/                      # Hermes, datasheet crawl settings
├── data/
│   ├── datasheets/              # Canonical RAG source (PDF + extracted .txt)
│   ├── products/                # product_catalog.csv / .json
│   ├── price_lists/             # CSV pseudo/real prices
│   ├── proposals/               # Generated PDFs (gitignored)
│   └── vector_store/            # Embedding index (metadata only in git)
├── scripts/                     # harvest, consolidate, rebuild_rag, catalog, prices
├── gauging-datasheets/          # Reference index + seed extracts
└── siemens_brand_knowledge.md   # Curated brand template (in progress)
```

---

## Known limitations (honest MVP scope)

- **Product codes & prices** are partly heuristic; realistic quoting needs per-brand curation (Siemens first).
- **Siemens datasheets** are under-represented vs GA site crawl; principal PDFs often need manual URLs or separate harvest.
- **First quote after API restart** can take ~1 minute (RAG index load); subsequent quotes are faster.
- **Hermes** is wired but optional; default path uses built-in orchestrator + Grok.
- **Not production-hardened**: auth, audit trail, ERP integration, and formal approval workflow are out of scope for this pilot.

---

## Roadmap (post-pitch)

1. Interview-driven **Siemens** brand catalog → gold standard for other principals  
2. Curated price lists from distributor Excel (replace pseudo CSV)  
3. Brand Knowledge Interviewer in Streamlit  
4. Stronger application/industry tagging in RAG metadata  
5. Branded PDF template (logo, T&C, validity)  
6. Optional Hermes for offline catalog maintenance only  

---

## Security

- Never commit `.env` or API keys (see `.gitignore`).
- Rotate keys if exposed in chat or logs.

---

## License

Internal use — **Gauging & Automation Pte Ltd**.
