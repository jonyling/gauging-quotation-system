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
    st.divider()
    st.subheader("SI-OS Commercial Context")
    outdoor_sales_briefed = st.checkbox("Outdoor Sales briefed?", value=False)
    project_stage = st.selectbox(
        "Project stage",
        ["Unknown", "Budgetary", "Active_Tender", "Urgent_Replacement", "Repeat_Spare"],
    )
    price_sensitivity = st.selectbox(
        "Price sensitivity",
        ["Unknown", "High_Competitive", "Balanced", "Spec_Driven"],
    )
    is_special_project_discount = st.checkbox(
        "Special project / special discount (Tier 3 → GM)", value=False
    )

    if health:
        st.success("API connected")
        if health.get("rag_index_stale"):
            st.warning(
                f"RAG index is **stale** ({health.get('datasheet_count', 0)} files, "
                f"{health.get('rag_chunks_indexed', 0)} chunks indexed). "
                "Running stopword-filtered keyword search fallback."
            )
        else:
            st.caption(
                f"RAG: {health.get('rag_chunks_indexed', '?')} chunks from "
                f"{health.get('datasheet_count', '?')} datasheets"
            )
        with st.expander("Backend health JSON", expanded=False):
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


def _kpi_card(label: str, value: str, accent: str = "#38BDF8") -> str:
    return (
        f'<div style="background:#111A2E;border:1px solid #1E293B;border-top:3px solid {accent};'
        f'border-radius:10px;padding:12px 14px;margin-bottom:8px;">'
        f'<div style="font-size:12px;color:#94A3B8;text-transform:uppercase;letter-spacing:0.04em;">{label}</div>'
        f'<div style="font-size:18px;font-weight:700;color:#F8FAFC;margin-top:4px;">{value}</div>'
        f"</div>"
    )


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
        try:
            payload = {
                "customer_name": customer,
                "project_name": project,
                "requirements_text": prompt,
                "quantity_hint": int(quantity),
                "include_pricing": include_pricing,
                "generate_pdf": generate_pdf,
                "outdoor_sales_briefed": outdoor_sales_briefed,
                "project_stage": project_stage,
                "price_sensitivity": price_sensitivity,
                "is_special_project_discount": is_special_project_discount,
            }
            resp = httpx.post(
                f"{API_BASE}/api/quote/draft",
                json=payload,
                timeout=300.0,
            )
            resp.raise_for_status()
            data = resp.json()
            st.session_state.last_quote = data

            gov = data.get("governance_report")
            if gov:
                st.markdown("### 🛡️ SI-OS Ontology Governance Cockpit")
                c1, c2, c3, c4 = st.columns(4)
                c1.markdown(
                    _kpi_card("Routing Dept", gov.get("routing_department", "Indoor Sales"), "#38BDF8"),
                    unsafe_allow_html=True,
                )
                c2.markdown(
                    _kpi_card(
                        "Required GP Floor",
                        f"≥ {gov.get('required_gp_floor_pct', 25.0):.0f}%",
                        "#F59E0B",
                    ),
                    unsafe_allow_html=True,
                )
                c3.markdown(
                    _kpi_card(
                        "Data Isolation",
                        "Tier 3 Restricted"
                        if "Tier_3" in gov.get("data_tier", "")
                        else "Tier 2 · LLM Isolated",
                        "#10B981",
                    ),
                    unsafe_allow_html=True,
                )
                blocked = bool(gov.get("release_blocked"))
                c4.markdown(
                    _kpi_card(
                        "Release Status",
                        "BLOCKED (Draft)" if blocked else "CLEAR TO SEND",
                        "#EF4444" if blocked else "#10B981",
                    ),
                    unsafe_allow_html=True,
                )

                if gov.get("pdf_watermark"):
                    st.error(f"🚫 {gov['pdf_watermark']}")

                if gov.get("catalog_gap_alert"):
                    st.error(f"📦 {gov['catalog_gap_alert']}")

                if gov.get("excluded_products"):
                    ex_list = ", ".join(
                        f"`{p.get('product_code')}` ({p.get('title', '')})"
                        for p in gov["excluded_products"]
                    )
                    st.error(f"🛑 **Physics-Quarantined SKUs (removed before pricing):** {ex_list}")

                if gov.get("physics_alerts"):
                    st.markdown("**⚠️ Engineering Physics Guardrails**")
                    for alert in gov["physics_alerts"]:
                        sev = alert.get("severity", "WARNING")
                        flagged = alert.get("flagged_product_codes") or []
                        flag_txt = f" · Flagged SKUs: `{', '.join(flagged)}`" if flagged else ""
                        msg = f"**[{sev}] {alert.get('title', '')}**{flag_txt}\n\n{alert.get('message', '')}"
                        if sev == "CRITICAL":
                            st.error(msg)
                        else:
                            st.warning(msg)

                if gov.get("gm_approval_triggers"):
                    st.markdown("**🔐 Mandatory GM Approval Gates**")
                    for gate in gov["gm_approval_triggers"]:
                        st.warning(f"**{gate.get('gate_id')} — {gate.get('name')}:** {gate.get('reason')}")

                col_sales, col_eng = st.columns(2)
                with col_sales:
                    if gov.get("outdoor_sales_brief_card"):
                        with st.expander(
                            f"📋 Outdoor Sales Brief Card ({len(gov['outdoor_sales_brief_card'])} questions)",
                            expanded=True,
                        ):
                            for idx, q in enumerate(gov["outdoor_sales_brief_card"], 1):
                                st.markdown(f"{idx}. {q}")
                with col_eng:
                    if gov.get("engineering_clarifications"):
                        with st.expander(
                            f"🔧 Engineering Clarifications ({len(gov['engineering_clarifications'])} items)",
                            expanded=True,
                        ):
                            for idx, q in enumerate(gov["engineering_clarifications"], 1):
                                st.markdown(f"{idx}. {q}")

                if gov.get("cross_sell_opportunities"):
                    st.markdown("**🚀 Strategic Cross-Sell & Verified Moats**")
                    for op in gov["cross_sell_opportunities"]:
                        st.info(
                            f"**{op.get('pillar_name')}** (`{', '.join(op.get('commercial_models', []))}`)\n\n"
                            f"{op.get('recommended_addon', '')}"
                        )
                    if gov.get("leveraged_moats"):
                        st.caption("Verified G&A Moats Applicable: " + ", ".join(gov["leveraged_moats"]))

                st.divider()

            req = data.get("structured_requirements", {})
            with st.expander("Parsed requirements", expanded=False):
                st.json(req)

            meta = data.get("metadata", {})
            if meta.get("rag_chunk_count"):
                st.caption(f"RAG index: {meta['rag_chunk_count']} chunks searched")

            st.markdown("**Matching products (RAG — surviving physics filter)**")
            matched = data.get("matched_products", [])
            if not matched:
                st.info("No surviving datasheets matched this specification — see Catalog Coverage Gap above.")
            for p in matched:
                st.markdown(
                    f"- **{p['product_code']}** — {p.get('title', '')} "
                    f"(score: {p.get('relevance_score', 'n/a')}) · `{p.get('source_file', '')}`"
                )
                if p.get("excerpt"):
                    with st.expander(f"Datasheet excerpt: {p['product_code']}", expanded=False):
                        st.text(p["excerpt"][:900])

            if data.get("line_items"):
                st.markdown("**Draft line items (Customer Sell Prices — TBD where unpriced)**")
                rows = [
                    "| Product Code | Description | Qty | Unit Sell (SGD) | Line Total (SGD) |",
                    "| :--- | :--- | :---: | :---: | :---: |",
                ]
                for li in data["line_items"]:
                    up = f"{li['unit_price']:,.2f}" if li.get("unit_price") is not None else "TBD"
                    lt = f"{li['line_total']:,.2f}" if li.get("line_total") is not None else "TBD"
                    rows.append(
                        f"| `{li['product_code']}` | {str(li.get('description', ''))[:55]} | "
                        f"{li.get('quantity', 1)} | {up} | {lt} |"
                    )
                st.markdown("\n".join(rows))

                k1, k2 = st.columns(2)
                sub_val = (
                    f"{data['subtotal']:,.2f} {data.get('currency', 'SGD')}"
                    if data.get("subtotal") is not None
                    else "TBD"
                )
                k1.markdown(_kpi_card("Quote Subtotal (Sell)", sub_val, "#38BDF8"), unsafe_allow_html=True)
                gp_val = (
                    f"{meta['quote_gross_margin_pct']:.1f}%"
                    if meta.get("quote_gross_margin_pct") is not None
                    else "Restricted / TBD"
                )
                k2.markdown(_kpi_card("Est. Gross Margin (Internal)", gp_val, "#F59E0B"), unsafe_allow_html=True)

            st.markdown("**Solution summary**")
            st.markdown(data.get("solution_summary", ""))

            st.markdown("**Proposal draft**")
            st.markdown(data.get("proposal_draft", ""))

            if data.get("pdf_path"):
                st.success(f"📄 Watermarked draft PDF saved locally: `{data['pdf_path']}`")

            summary = (
                f"Evaluated **{len(matched)}** surviving product(s) · "
                f"Routing: **{gov.get('routing_department', 'Indoor Sales') if gov else 'Indoor Sales'}** · "
                f"Status: **{'BLOCKED (Draft)' if gov and gov.get('release_blocked') else 'Ready'}**."
            )
            st.session_state.messages.append({"role": "assistant", "content": summary})
            st.markdown(summary)

        except httpx.HTTPStatusError as exc:
            st.error(f"API error: {exc.response.text}")
        except Exception as exc:
            st.error(f"Request failed: {exc}")

# Persisted last quote expander
if st.session_state.last_quote:
    with st.expander("Raw API response (debug)", expanded=False):
        st.json(st.session_state.last_quote)
