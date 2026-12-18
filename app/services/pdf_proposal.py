"""Generate professional PDF proposals from draft quote data."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import Settings
from app.models.schemas import DraftQuoteResponse


def generate_proposal_pdf(
    settings: Settings,
    quote: DraftQuoteResponse,
    customer_name: str,
    project_name: str,
) -> Path:
    settings.proposals_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project_name)[:40]
    out_path = settings.proposals_dir / f"proposal_{safe_name}_{datetime.now():%Y%m%d_%H%M%S}.pdf"

    doc = SimpleDocTemplate(str(out_path), pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#1a365d"),
    )
    body = styles["Normal"]

    story = []
    if quote.governance_report and quote.governance_report.pdf_watermark:
        warn_style = ParagraphStyle(
            "WatermarkBanner",
            parent=styles["Normal"],
            fontSize=10,
            textColor=colors.white,
            backColor=colors.HexColor("#c53030"),
            borderPadding=6,
            leading=14,
        )
        story.append(Paragraph(f"<b>{quote.governance_report.pdf_watermark}</b>", warn_style))
        story.append(Spacer(1, 0.4 * cm))

    story.extend(
        [
            Paragraph(settings.company_name, title_style),
            Paragraph(f"Website: {settings.company_website}", body),
            Spacer(1, 0.5 * cm),
            Paragraph(f"<b>Proposal:</b> {project_name}", body),
            Paragraph(f"<b>Customer:</b> {customer_name}", body),
            Paragraph(f"<b>Date:</b> {datetime.now():%d %B %Y}", body),
            Spacer(1, 0.5 * cm),
            Paragraph("<b>Solution Summary</b>", styles["Heading2"]),
            Paragraph(quote.solution_summary.replace("\n", "<br/>"), body),
            Spacer(1, 0.5 * cm),
            Paragraph("<b>Recommended Products</b>", styles["Heading2"]),
        ]
    )

    table_data = [["Code", "Description", "Qty", "Unit (SGD)", "Line Total"]]
    for item in quote.line_items:
        table_data.append(
            [
                item.product_code,
                item.description[:60],
                str(item.quantity),
                f"{item.unit_price:.2f}" if item.unit_price else "TBD",
                f"{item.line_total:.2f}" if item.line_total else "TBD",
            ]
        )
    if quote.subtotal is not None:
        table_data.append(["", "", "", "Subtotal", f"{quote.subtotal:.2f} {quote.currency}"])

    table = Table(table_data, colWidths=[3 * cm, 7 * cm, 1.5 * cm, 2.5 * cm, 2.5 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c5282")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph("<b>Proposal Narrative</b>", styles["Heading2"]))
    story.append(Paragraph(quote.proposal_draft.replace("\n", "<br/>"), body))

    doc.build(story)
    return out_path
