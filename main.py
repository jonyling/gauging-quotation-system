"""
Streamlit frontend — chat-style RFQ intake and draft quote display.

Run with:
  streamlit run main.py

Ensure the FastAPI backend is running (see README).
"""

from __future__ import annotations

import os
from pathlib import Path

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="GA Proposal Assistant",
    page_icon="📋",
    layout="wide",
)

st.title("Gauging & Automation — Proposal Assistant")
st.caption(
    "Internal quotation tool · Flow · Level · Pressure · Temperature · Tank Gauging"
)

# Session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_quote" not in st.session_state:
    st.session_state.last_quote = None


def check_api() -> dict | None:
    try:
        r = httpx.get(f"{API_BASE}/api/health", timeout=5.0)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        st.sidebar.error(f"API unreachable: {exc}")
        return None


health = check_api()
with st.sidebar:
    st.header("Settings")
    customer = st.text_input("Customer name", value="ABC Pte Ltd")
    project = st.text_input("Project / RFQ title", value="Instrument Upgrade")
    quantity = st.number_input("Default quantity", min_value=1, value=1, step=1)
    include_pricing = st.checkbox("Include pricing", value=True)
    generate_pdf = st.checkbox(
        "Generate PDF proposal (saved to data/proposals/)",
        value=True,
        help="Final customer deliverable is the PDF file.",
    )

    if health:
        st.success("API connected")
        if health.get("rag_index_stale"):
            st.warning(
                f"RAG index is **stale** ({health.get('datasheet_count', 0)} files, "
                f"{health.get('rag_chunks_indexed', 0)} chunks indexed). "
                "Click **Rebuild RAG index** before quoting."
            )
        else:
            st.caption(
                f"RAG: {health.get('rag_chunks_indexed', '?')} chunks from "
                f"{health.get('datasheet_count', '?')} datasheets"
            )
        st.json(health)
        if st.button("Download datasheets (Gauging site)"):
            with st.spinner("Harvesting PDFs from gauging.com.sg…"):
                resp = httpx.post(
                    f"{API_BASE}/api/datasheets/harvest",
                    params={"extract_text": True, "reindex": True},
                    timeout=600.0,
                )
                if resp.is_success:
                    data = resp.json()
                    st.success(data.get("harvest_summary", "Harvest complete"))
                    with st.expander("Harvest details"):
                        st.json(data.get("harvest_report", {}))
                else:
                    st.error(resp.text)
        if st.button("Rebuild RAG index"):
            with st.spinner("Indexing datasheets…"):
                resp = httpx.post(f"{API_BASE}/api/datasheets/reindex-only", timeout=120.0)
                if resp.is_success:
                    st.info(resp.json())
                else:
                    st.error(resp.text)
    else:
        st.warning("Start backend: `uvicorn app.main:app --reload`")

# Chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User input
if prompt := st.chat_input("Describe customer requirements (instruments, range, Ex rating, qty…)"):
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Running agents: intake → RAG → pricing → design → proposal…"):
            try:
                payload = {
                    "customer_name": customer,
                    "project_name": project,
                    "requirements_text": prompt,
                    "quantity_hint": int(quantity),
                    "include_pricing": include_pricing,
                    "generate_pdf": generate_pdf,
                }
                resp = httpx.post(
                    f"{API_BASE}/api/quote/draft",
                    json=payload,
                    timeout=300.0,
                )
                resp.raise_for_status()
                data = resp.json()
                st.session_state.last_quote = data

                req = data.get("structured_requirements", {})
                st.markdown("**Parsed requirements**")
                st.json(req)

                meta = data.get("metadata", {})
                if meta.get("rag_chunk_count"):
                    st.caption(f"RAG index: {meta['rag_chunk_count']} chunks searched")

                st.markdown("**Matching products (RAG)**")
                for p in data.get("matched_products", []):
                    st.markdown(
                        f"- **{p['product_code']}** — {p.get('title', '')} "
                        f"(score: {p.get('relevance_score', 'n/a')}) · `{p.get('source_file', '')}`"
                    )
                    if p.get("excerpt"):
                        with st.expander(f"Datasheet excerpt: {p['product_code']}", expanded=False):
                            st.text(p["excerpt"][:900])

                if meta.get("rag_ranking_note"):
                    st.markdown("**RAG + AI ranking**")
                    st.markdown(meta["rag_ranking_note"])

                if data.get("line_items"):
                    st.markdown("**Draft line items**")
                    st.dataframe(data["line_items"], use_container_width=True)
                    if data.get("subtotal"):
                        st.metric("Quote subtotal (sell)", f"{data['subtotal']:.2f} {data.get('currency', 'SGD')}")
                    meta_p = data.get("metadata", {})
                    if meta_p.get("quote_gross_margin_pct") is not None:
                        st.metric("Est. gross margin", f"{meta_p['quote_gross_margin_pct']:.1f}%")
                    if meta_p.get("quote_total_list"):
                        st.caption(
                            f"List total: {meta_p['quote_total_list']:.2f} · "
                            f"Cost total: {meta_p.get('quote_total_cost', 0):.2f} · "
                            f"{meta_p.get('pricing_model', '')}"
                        )

                st.markdown("**Solution summary**")
                st.markdown(data.get("solution_summary", ""))

                st.markdown("**Proposal draft**")
                st.markdown(data.get("proposal_draft", ""))

                if data.get("pdf_path"):
                    pdf_path = data["pdf_path"]
                    st.success(f"PDF saved: `{pdf_path}`")
                    try:
                        with open(pdf_path, "rb") as pdf_file:
                            st.download_button(
                                label="Download proposal PDF",
                                data=pdf_file.read(),
                                file_name=Path(pdf_path).name,
                                mime="application/pdf",
                            )
                    except OSError as exc:
                        st.warning(f"Could not open PDF for download: {exc}")

                summary = (
                    f"Matched **{len(data.get('matched_products', []))}** products. "
                    "See panels above for BOM, pricing, and proposal text."
                )
                st.session_state.messages.append({"role": "assistant", "content": summary})
                st.markdown(summary)

            except httpx.HTTPStatusError as exc:
                st.error(f"API error: {exc.response.text}")
            except Exception as exc:
                st.error(f"Request failed: {exc}")

# Persisted last quote expander
if st.session_state.last_quote:
    with st.expander("Raw API response (debug)"):
        st.json(st.session_state.last_quote)
