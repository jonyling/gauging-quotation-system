"""Pydantic models for API request/response contracts."""

from typing import Any

from pydantic import BaseModel, Field


class QuoteRequest(BaseModel):
    """Customer requirements submitted from Streamlit or external clients."""

    customer_name: str = Field(default="Customer", description="End customer name")
    project_name: str = Field(default="Project", description="Project or RFQ title")
    requirements_text: str = Field(
        ...,
        min_length=10,
        description="Free-text RFQ: instruments, ranges, area classification, qty, etc.",
    )
    quantity_hint: int = Field(default=1, ge=1)
    include_pricing: bool = Field(default=True)
    generate_pdf: bool = Field(default=False)


class StructuredRequirements(BaseModel):
    """Output from Requirements Intake Agent."""

    instrument_types: list[str] = Field(default_factory=list)
    measurement_parameters: list[str] = Field(default_factory=list)
    process_conditions: list[str] = Field(default_factory=list)
    hazardous_area: str | None = None
    quantity: int = 1
    notes: str = ""
    raw_summary: str = ""


class ProductMatch(BaseModel):
    """A datasheet-backed product candidate."""

    product_code: str
    title: str
    brand: str = ""
    category: str = ""
    relevance_score: float = 0.0
    excerpt: str = ""
    source_file: str = ""


class QuoteLineItem(BaseModel):
    product_code: str
    description: str
    quantity: int = 1
    unit_price: float | None = None  # customer sell price when margin columns present
    list_price: float | None = None
    cost_price: float | None = None
    gross_margin_pct: float | None = None
    line_total: float | None = None
    currency: str = "SGD"


class DraftQuoteResponse(BaseModel):
    """End-to-end pipeline result for the UI."""

    structured_requirements: StructuredRequirements
    matched_products: list[ProductMatch]
    line_items: list[QuoteLineItem]
    solution_summary: str
    proposal_draft: str
    subtotal: float | None = None
    currency: str = "SGD"
    pdf_path: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool
    hermes_enabled: bool
    datasheet_count: int
    price_list_count: int
