"""Load Excel/CSV price lists and resolve unit prices by product code."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from app.core.config import Settings
from app.models.schemas import QuoteLineItem

logger = logging.getLogger(__name__)

PRICE_EXTENSIONS = {".csv", ".xlsx", ".xls"}


class PricingService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.price_dir = Path(settings.price_lists_dir)
        self._df: pd.DataFrame | None = None

    def list_price_files(self) -> list[Path]:
        if not self.price_dir.exists():
            return []
        files = []
        for ext in PRICE_EXTENSIONS:
            files.extend(self.price_dir.glob(f"*{ext}"))
        return sorted(files)

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
        rename_map = {
            "part_no": "product_code",
            "part_number": "product_code",
            "sku": "product_code",
            "model": "product_code",
            "description": "description",
            "unit_price": "unit_price",
            "price": "unit_price",
            "sell_price": "unit_price",
        }
        # Keep list_price column when present (do not overwrite with unit_price alias)
        for old, new in rename_map.items():
            if old in df.columns and new not in df.columns:
                df = df.rename(columns={old: new})
        # Prefer sell_price for quoting; fall back to list_price
        if "unit_price" not in df.columns and "list_price" in df.columns:
            df["unit_price"] = df["list_price"]
        if "sell_price" in df.columns:
            df["unit_price"] = df["sell_price"].fillna(df.get("unit_price"))
        return df

    def load_price_lists(self, force: bool = False) -> int:
        if self._df is not None and not force:
            return len(self._df)

        frames = []
        for path in self.list_price_files():
            try:
                if path.suffix.lower() == ".csv":
                    part = pd.read_csv(path)
                else:
                    part = pd.read_excel(path)
                part = self._normalize_columns(part)
                part["source_file"] = path.name
                frames.append(part)
            except Exception as exc:
                logger.warning("Failed to load price list %s: %s", path, exc)

        if not frames:
            self._df = pd.DataFrame(
                columns=["product_code", "description", "unit_price", "currency"]
            )
            return 0

        self._df = pd.concat(frames, ignore_index=True)
        if "product_code" in self._df.columns:
            self._df["product_code"] = (
                self._df["product_code"].astype(str).str.strip().str.upper()
            )
        return len(self._df)

    def lookup(self, product_code: str) -> dict | None:
        self.load_price_lists()
        if self._df is None or self._df.empty:
            return None
        code = product_code.strip().upper()
        row = self._df[self._df["product_code"] == code]
        if row.empty:
            norm = code.replace("-", "").replace(" ", "")
            normalized_col = (
                self._df["product_code"].str.replace("-", "", regex=False).str.replace(" ", "", regex=False)
            )
            row = self._df[normalized_col == norm]
        if row.empty:
            return None
        r = row.iloc[0]

        def _pos_float(val) -> float | None:
            if val is None or pd.isna(val):
                return None
            f = float(val)
            return f if f > 0 else None

        list_p = _pos_float(r.get("list_price")) if "list_price" in r else None
        cost_p = _pos_float(r.get("cost_price")) if "cost_price" in r else None
        sell_p = _pos_float(r.get("unit_price"))
        margin = _pos_float(r.get("gross_margin_pct")) if "gross_margin_pct" in r else None
        return {
            "product_code": code,
            "description": str(r.get("description", product_code)),
            "unit_price": sell_p,
            "list_price": list_p,
            "cost_price": cost_p,
            "sell_price": sell_p,
            "gross_margin_pct": margin,
            "distributor_discount_pct": _pos_float(r.get("distributor_discount_pct"))
            if "distributor_discount_pct" in r
            else None,
            "sell_markup_pct": _pos_float(r.get("sell_markup_pct"))
            if "sell_markup_pct" in r
            else None,
            "brand": str(r.get("brand", "")),
            "currency": str(r.get("currency", "SGD")),
        }

    def build_line_items(
        self,
        product_codes: list[str],
        descriptions: dict[str, str],
        quantity: int = 1,
    ) -> list[QuoteLineItem]:
        items = []
        seen: set[str] = set()
        for code in product_codes:
            norm_code = code.strip().upper()
            if norm_code in seen:
                continue
            seen.add(norm_code)
            price_row = self.lookup(code)
            desc = descriptions.get(code, code)
            unit = price_row["unit_price"] if price_row else None
            currency = price_row.get("currency", "SGD") if price_row else "SGD"
            if price_row and price_row.get("description"):
                desc = price_row["description"]
            line_total = round(unit * quantity, 2) if unit is not None else None
            items.append(
                QuoteLineItem(
                    product_code=code,
                    description=desc,
                    quantity=quantity,
                    unit_price=unit,
                    list_price=price_row.get("list_price") if price_row else None,
                    cost_price=price_row.get("cost_price") if price_row else None,
                    gross_margin_pct=price_row.get("gross_margin_pct") if price_row else None,
                    line_total=line_total,
                    currency=currency,
                )
            )
        return items
