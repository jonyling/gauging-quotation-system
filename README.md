# Gauging & Automation — Proposal & Quotation System

Multi-agent internal tool for **Gauging & Automation (Singapore)** to turn customer RFQs into datasheet-backed product matches, priced line items, and draft proposals. Built with **FastAPI**, **Streamlit**, **xAI Grok**, and optional **Hermes Agent**.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit main.py] --> API[FastAPI app/]
    API --> ORCH[QuoteOrchestrator]
    ORCH --> A1[Requirements Intake]
    ORCH --> A2[Product Matching RAG]
    ORCH --> A3[Pricing]
    ORCH --> A4[Solution Design]
    ORCH --> A5[Proposal Generator]
    A2 --> RAG[data/datasheets]
    A3 --> PL[data/price_lists]
    A5 --> PDF[data/proposals]
```

| Component | Path |
|-----------|------|
| Streamlit UI | `main.py` |
| FastAPI backend | `app/main.py` |
| Agents | `agents/` |
| Hermes config | `config/hermes.yaml` |
| Datasheets (RAG) | `data/datasheets/` |
| Price lists | `data/price_lists/` |
| Generated PDFs | `data/proposals/` |

## Quick start

### 1. Python environment

Use **one** environment for both API and Streamlit (e.g. your `nvidia_project` conda env):

```powershell
cd 16_IA-Distributor_Proposal-system
conda activate nvidia_project
pip install -r requirements.txt
```

If uvicorn fails with `ModuleNotFoundError: No module named 'reportlab'`, you installed
packages in a different env — run `pip install -r requirements.txt` in the env where you
run `uvicorn`.

### 2. Environment variables

```bash
copy .env.example .env
```

Edit `.env` and set `XAI_API_KEY` from [xAI Console](https://console.x.ai/) for Grok-powered agents. The pipeline still runs without it (rule-based intake + local RAG).

### 3. Seed product datasheets

Copy existing extracts from `gauging-datasheets/`:

```bash
python scripts/seed_datasheets.py
```

Or manually place `.txt`, `.md`, or `.pdf` files under `data/datasheets/`.

### 4. Start backend

```powershell
conda activate nvidia_project   # or your env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Or: `.\scripts\run_api.ps1` (installs missing deps, then starts the server)

Open API docs: http://127.0.0.1:8000/docs

### 5. Start Streamlit UI

In a second terminal:

```bash
streamlit run main.py
```

### 6. Try an example RFQ

In the chat input:

> Need 2x pressure transmitters, 0–10 bar, 4–20 mA, stainless diaphragm, Zone 2. Also a flow totalizer for skid metering, LCD display.

You should see parsed requirements, RAG-matched products (e.g. SUP-P300, PD6928), line items from `data/price_lists/sample_prices.csv`, solution summary, and proposal draft.

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Service status, datasheet/price list counts |
| POST | `/api/quote/draft` | Full multi-agent pipeline |
| POST | `/api/rag/reindex` | Rebuild embedding index |
| GET | `/api/products/search?q=...` | Semantic product search |

## Agents

1. **Requirements Intake** — structured fields from free text (Grok or rules).
2. **Product Matching & RAG** — semantic search over datasheets.
3. **Pricing** — Excel/CSV price list lookup.
4. **Solution Design** — BOM and scope narrative.
5. **Proposal Generator** — customer-facing draft; optional PDF via ReportLab.

Orchestration: `agents/orchestrator.py` (sequential pipeline). Set `HERMES_ENABLED=true` to delegate intake to [Hermes Agent](https://github.com/NousResearch/hermes-agent) when installed.

## Hermes Agent (optional — not required)

**You do not need Hermes** for this project. The built-in `QuoteOrchestrator` already runs all five agents using **Grok 4.3 via xAI** when `XAI_API_KEY` is set.

Hermes is only needed if you want Nous Research’s full agent runtime (persistent memory, sub-agents, messaging gateway).

### Why the install failed on Windows

The official installer is a **bash** script (`install.sh`). In PowerShell:

- `curl` is an alias for `Invoke-WebRequest` (not Unix `curl -fsSL`)
- `irm ... | iex` pipes **bash syntax** into PowerShell, which causes parse errors like `Missing '(' after 'if'`

### Windows options (if you still want Hermes)

1. **Recommended:** Use **WSL2** (Ubuntu), then run the bash installer there.
2. Or install via pip inside your conda env (large dependency tree):
   ```bash
   pip install git+https://github.com/NousResearch/hermes-agent.git
   ```
3. Then set in `.env`: `HERMES_ENABLED=true` and restart the API.

Tune behavior in `config/hermes.yaml`.

## Price lists

Place distributor files in `data/price_lists/`:

- **CSV / Excel** with columns such as `product_code`, `description`, `unit_price`, `currency`
- Aliases supported: `part_no`, `sku`, `price`, `list_price`

## PDF proposals

Enable **Generate PDF proposal** in the Streamlit sidebar, or POST with `"generate_pdf": true`. Output path is returned in `pdf_path` under `data/proposals/`.

## Project layout

```
├── main.py                 # Streamlit UI
├── app/
│   ├── main.py             # FastAPI app
│   ├── api/routes/quote.py
│   ├── core/config.py
│   ├── models/schemas.py
│   └── services/           # RAG, pricing, LLM, PDF
├── agents/                 # Five agents + orchestrator
├── config/hermes.yaml
├── data/
│   ├── datasheets/
│   ├── price_lists/
│   ├── proposals/
│   └── vector_store/
├── scripts/seed_datasheets.py
├── requirements.txt
└── .env.example
```

## Extending

- Add datasheets → run **Rebuild RAG index** in sidebar or `POST /api/rag/reindex`.
- Add agents by subclassing `agents/base.py` and registering in `QuoteOrchestrator`.
- Swap orchestration to LangGraph using `langgraph` (listed in `requirements.txt`) for parallel branches.
- Wire brand/category metadata from `00_INDEX_Brands_and_Categories.md` into RAG chunk metadata.

## License

Internal use — Gauging & Automation Pte Ltd.
