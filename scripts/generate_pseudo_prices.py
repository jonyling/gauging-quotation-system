"""
Build pseudo LIST price catalog from all indexed datasheets.

Output: data/price_lists/ga_pseudo_list_prices_2026.csv

Columns support Gauging margin model:
  list_price → apply distributor_discount_pct → cost_price
  cost_price → apply sell_markup_pct → sell_price (quoted to customer)
  gross_margin_pct = (sell - cost) / sell
"""

from __future__ import annotations

import csv
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings
from app.services.rag import RAGService

OUTPUT = ROOT / "data" / "price_lists" / "ga_pseudo_list_prices_2026.csv"
PRODUCT_CATALOG = ROOT / "data" / "products" / "product_catalog.csv"

# Default commercial terms (INTERNAL DEMO — adjust per principal contract)
DEFAULT_DISCOUNT_PCT = 35.0  # % off list → distributor buy
DEFAULT_MARKUP_PCT = 22.0  # % on cost → customer sell

# Base list price (SGD) by product category keyword in filename/title
CATEGORY_BASE = {
    "pressure": 850,
    "flow": 1200,
    "level": 1800,
    "temperature": 650,
    "radar": 2200,
    "transmitter": 900,
    "switch": 420,
    "gauge": 380,
    "totalizer": 1100,
    "controller": 1400,
    "computer": 2500,
    "recorder": 2000,
    "analyzer": 3500,
    "valve": 750,
    "isolator": 480,
    "barrier": 520,
    "spd": 320,
    "leak": 4500,
    "tank": 5000,
    "weighing": 1100,
    "meter": 950,
    "brochure": 0,
    "manual": 0,
    "case_study": 0,
    "guide": 0,
    "presentation": 0,
    "form": 0,
    "article": 0,
    "catalogue": 150,  # accessory catalog nominal
    "default": 750,
}

BRAND_FROM_CODE = [
    (r"^SUP-", "Supmea"),
    (r"^PD\d", "Precision Digital"),
    (r"^SITRANS", "Siemens"),
    (r"^GS\d", "Chenzhu"),
    (r"^CZLB", "Chenzhu"),
    (r"^T-24", "Chenzhu"),
    (r"^GA-", "Labkotec"),
    (r"^IDOIL", "Labkotec"),
    (r"^OMS-", "Labkotec"),
    (r"^WBS", "Labkotec"),
    (r"^CS ", "CS Instruments"),
    (r"ROSEMOUNT", "Emerson Rosemount"),
    (r"LEAKWISE", "Leakwise"),
    (r"BARTON", "Cameron"),
    (r"FLUIDWELL", "Fluidwell"),
]


def infer_brand(code: str, title: str) -> str:
    u = f"{code} {title}".upper()
    for pat, brand in BRAND_FROM_CODE:
        if re.search(pat, u, re.I):
            return brand
    if "CHENZHU" in u or "GS85" in u:
        return "Chenzhu"
    if "LABKOTEC" in u or "IDOIL" in u:
        return "Labkotec"
    if "G&A" in u or "GA BROCHURE" in u:
        return "Gauging & Automation"
    return "General"


def infer_category(code: str, title: str) -> str:
    t = f"{code} {title}".lower()
    if any(x in t for x in ("brochure", "presentation", "company profile")):
        return "brochure"
    if "case study" in t or "case_study" in t:
        return "case_study"
    if any(x in t for x in ("manual", "user manual", "e-manual")):
        return "manual"
    if any(x in t for x in ("guide", "article", "comparison", "strategies")):
        return "guide"
    if "form" in t and "transform" not in t:
        return "form"
    if "catalogue" in t or "catalog" in t:
        return "catalogue"
    for cat in CATEGORY_BASE:
        if cat in ("default", "brochure", "manual", "case_study", "guide", "presentation", "form", "article"):
            continue
        if cat.replace("_", " ") in t or cat in t:
            return cat
    if re.search(r"transmitter", t):
        return "transmitter"
    if re.search(r"sensor", t):
        return "transmitter"
    return "default"


def stable_jitter(code: str, lo: float = 0.85, hi: float = 1.15) -> float:
    h = int(hashlib.md5(code.encode()).hexdigest()[:8], 16)
    return lo + (h % 1000) / 1000 * (hi - lo)


def list_price_for(code: str, title: str, category: str) -> float:
    base = float(CATEGORY_BASE.get(category, CATEGORY_BASE["default"]))
    if base == 0:
        return 0.0
    mult = stable_jitter(code)
    # Ex / hazardous premium
    if re.search(r"ex|protex|hazardous|zone", f"{code} {title}", re.I):
        mult *= 1.35
    return round(base * mult, 2)


def calc_commercial(list_price: float, discount_pct: float, markup_pct: float) -> tuple[float, float, float]:
    if list_price <= 0:
        return 0.0, 0.0, 0.0
    cost = round(list_price * (1 - discount_pct / 100), 2)
    sell = round(cost * (1 + markup_pct / 100), 2)
    margin = round((sell - cost) / sell * 100, 2) if sell > 0 else 0.0
    return cost, sell, margin


def main():
    settings = get_settings()
    rag = RAGService(settings)
    seen: dict[str, dict] = {}

    if PRODUCT_CATALOG.exists():
        with PRODUCT_CATALOG.open(encoding="utf-8", newline="") as f:
            source_rows = list(csv.DictReader(f))
    else:
        source_rows = []
        for path in rag.list_datasheet_files():
            source_rows.append(
                {
                    "product_code": rag._guess_product_code(path.name),
                    "title": path.stem.replace("_", " "),
                    "brand": "",
                    "category": "",
                    "sellable": "true",
                    "datasheet_file": str(path.relative_to(settings.datasheets_dir)),
                }
            )

    for source in source_rows:
        title = source.get("title") or source.get("description") or source["product_code"]
        key = source["product_code"].upper().strip()
        if key in seen:
            # Prefer shorter canonical codes (SUP-P300 over duplicate stems)
            if len(key) < len(seen[key]["product_code"]):
                pass
            else:
                continue

        brand = source.get("brand") or infer_brand(key, title)
        category = source.get("category") or infer_category(key, title)
        sellable = str(source.get("sellable", "true")).lower() == "true"
        list_p = list_price_for(key, title, category) if sellable else 0.0
        cost, sell, margin = calc_commercial(list_p, DEFAULT_DISCOUNT_PCT, DEFAULT_MARKUP_PCT)

        seen[key] = {
            "product_code": key,
            "description": title[:120],
            "brand": brand,
            "category": category,
            "list_price": list_p,
            "currency": "SGD",
            "distributor_discount_pct": DEFAULT_DISCOUNT_PCT,
            "cost_price": cost,
            "sell_markup_pct": DEFAULT_MARKUP_PCT,
            "sell_price": sell,
            "gross_margin_pct": margin,
            "price_list_type": "LIST",
            "notes": "INTERNAL_DEMO_ONLY — replace with principal list prices",
            "datasheet_file": source.get("datasheet_file", ""),
        }

    rows = sorted(seen.values(), key=lambda r: (r["brand"], r["product_code"]))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(rows[0].keys()) if rows else []
    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    sellable = sum(1 for r in rows if r["list_price"] > 0)
    print(f"Wrote {len(rows)} products ({sellable} with list price > 0) -> {OUTPUT}")


if __name__ == "__main__":
    main()
