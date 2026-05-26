"""Build a product-code catalog from downloaded datasheet text.

Outputs:
  data/products/product_catalog.csv
  data/products/product_catalog.json

This is a lightweight local "product database" for the proposal system. It is
derived from datasheet filenames plus model-code patterns found inside the
documents. Rows are marked with confidence so noisy catalog/manual matches can
be reviewed before production use.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # pyright: ignore[reportMissingImports]

load_dotenv(ROOT / ".env")

from app.core.config import get_settings
from app.services.rag import RAGService

PRODUCTS_DIR = ROOT / "data" / "products"
CSV_OUT = PRODUCTS_DIR / "product_catalog.csv"
JSON_OUT = PRODUCTS_DIR / "product_catalog.json"

NON_SELLABLE_KEYWORDS = (
    "brochure",
    "presentation",
    "company profile",
    "case study",
    "guide",
    "manual",
    "certificate",
    "form",
    "article",
    "comparison",
    "business ethics",
    "conducts",
    "licence",
    "license",
    "shipment",
    "radioactive material",
    "nea ir1",
)

CODE_PATTERNS = [
    r"\bSUP-[A-Z0-9]{2,12}\b",
    r"\bPD\d{3,5}[A-Z0-9-]*\b",
    r"\bGS\d{4}-?EX\b",
    r"\bGS\d{4}\b",
    r"\bCZLBX?-[A-Z0-9() -]{2,12}\b",
    r"\bT-24-EX-L\b",
    r"\bidOil-[A-Z0-9-]+\b",
    r"\bOMS-\d+\b",
    r"\bGA-\d+\b",
    r"\bWBS\s?\d{3,4}\b",
    r"\bSITRANS\s+[A-Z]{1,3}\d{2,4}\b",
    r"\bSITRANS-[A-Z0-9-]+\b",
    r"\bRosemount\s+\d{3,5}[A-Z]?\b",
    r"\bLB\s?\d{3,4}\b",
    r"\bDS\s?\d{2,4}\b",
]

BRAND_RULES = [
    (r"SUP-", "Supmea"),
    (r"\bPD\d", "Precision Digital"),
    (r"SITRANS|SIEMENS|SIPART|SIWAREX", "Siemens"),
    (r"Rosemount|TankRadar|TankMaster", "Emerson Rosemount"),
    (r"GS\d|CZLB|T-24-EX", "Chenzhu"),
    (r"idOil|OMS-|GA-\d|WBS", "Labkotec"),
    (r"Fluidwell", "Fluidwell"),
    (r"Barton", "Cameron"),
    (r"Berthold|LB\s?\d", "Berthold"),
    (r"Leakwise", "Leakwise"),
    (r"CS Instrument|DS\s?\d|PI\s?\d", "CS Instruments"),
]

CATEGORY_RULES = [
    (r"PD6928", "flow"),
    (r"pressure|bar|psi|mpa", "pressure"),
    (r"flow|totalizer|metering|batch", "flow"),
    (r"level|radar|tank|water bottom|separator", "level"),
    (r"temperature|thermocouple|rtd", "temperature"),
    (r"barrier|isolator|signal conditioner", "signal conditioning"),
    (r"surge|spd|lightning", "surge protection"),
    (r"analy[sz]er|gas|dew point|moisture", "analyzer"),
    (r"recorder|chart", "recorder"),
    (r"software|TankMaster", "software"),
]


def clean_code(code: str) -> str:
    code = re.sub(r"\s+", " ", code.strip())
    code = code.replace(" ", "-") if code.upper().startswith("SITRANS ") else code
    return code.upper()


def read_text(path: Path, rag: RAGService) -> str:
    try:
        return rag._read_file(path)
    except Exception:
        return ""


def is_non_sellable(title: str, text: str = "") -> bool:
    lower = f"{title} {text[:1000]}".lower()
    return any(k in lower for k in NON_SELLABLE_KEYWORDS)


def infer_brand(code: str, title: str, text: str) -> str:
    haystack = f"{code} {title} {text[:2000]}"
    for pattern, brand in BRAND_RULES:
        if re.search(pattern, haystack, re.I):
            return brand
    return "General"


def infer_category(title: str, text: str) -> str:
    # Filename/title is usually a stronger signal than body text because
    # datasheets mention many unrelated engineering terms.
    for pattern, category in CATEGORY_RULES:
        if re.search(pattern, title, re.I):
            return category

    haystack = f"{title} {text[:2500]}"
    for pattern, category in CATEGORY_RULES:
        if re.search(pattern, haystack, re.I):
            return category
    if is_non_sellable(title, text):
        return "reference"
    return "instrument"


def extract_codes_from_text(text: str) -> set[str]:
    codes: set[str] = set()
    for pattern in CODE_PATTERNS:
        for match in re.findall(pattern, text, flags=re.I):
            if isinstance(match, tuple):
                match = match[0]
            code = clean_code(str(match))
            # Avoid generic false positives and overly long fragments.
            if 3 <= len(code) <= 40:
                codes.add(code)
    return codes


def merge_row(rows: dict[str, dict], row: dict) -> None:
    code = row["product_code"]
    existing = rows.get(code)
    if not existing:
        rows[code] = row
        return

    # Prefer filename-derived rows over text-derived rows.
    if existing["confidence"] == "text_candidate" and row["confidence"] == "filename":
        rows[code] = row
        return

    if row["datasheet_file"] not in existing["datasheet_file"].split("; "):
        existing["datasheet_file"] += "; " + row["datasheet_file"]


def main() -> None:
    settings = get_settings()
    rag = RAGService(settings)
    files = rag.list_datasheet_files()
    PRODUCTS_DIR.mkdir(parents=True, exist_ok=True)

    rows: dict[str, dict] = {}
    for path in files:
        rel = str(path.relative_to(settings.datasheets_dir))
        title = path.stem.replace("_", " ")
        text = read_text(path, rag)
        primary_code = clean_code(rag._guess_product_code(path.name))
        non_sellable_doc = is_non_sellable(title, text)
        extracted_codes = set() if non_sellable_doc else extract_codes_from_text(text)

        # Always include the filename-derived product code.
        all_codes = {primary_code} | extracted_codes

        for code in sorted(all_codes):
            confidence = "filename" if code == primary_code else "text_candidate"
            brand = infer_brand(code, title, text)
            category = infer_category(title, text)
            sellable = not non_sellable_doc and category != "reference"
            snippet = re.sub(r"\s+", " ", text[:500]).strip()
            merge_row(
                rows,
                {
                    "product_code": code,
                    "title": title[:140],
                    "brand": brand,
                    "category": category,
                    "sellable": sellable,
                    "confidence": confidence,
                    "datasheet_file": rel,
                    "source_type": path.suffix.lower().lstrip("."),
                    "snippet": snippet,
                },
            )

    out_rows = sorted(rows.values(), key=lambda r: (r["brand"], r["product_code"]))
    fieldnames = [
        "product_code",
        "title",
        "brand",
        "category",
        "sellable",
        "confidence",
        "datasheet_file",
        "source_type",
        "snippet",
    ]

    with CSV_OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)

    JSON_OUT.write_text(json.dumps(out_rows, indent=2), encoding="utf-8")

    sellable_count = sum(1 for row in out_rows if row["sellable"])
    filename_count = sum(1 for row in out_rows if row["confidence"] == "filename")
    print(
        f"Wrote {len(out_rows)} product-code rows "
        f"({sellable_count} sellable, {filename_count} filename-derived) -> {CSV_OUT}"
    )


if __name__ == "__main__":
    main()
