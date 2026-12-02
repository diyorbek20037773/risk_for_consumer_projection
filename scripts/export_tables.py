"""Export processed tables to Excel-friendly files for manual EDA.

  python scripts/export_tables.py

Writes data/export/*.csv (UTF-8 with BOM so Excel shows Cyrillic correctly)
and data/export/*.xlsx. Re-run after `python -m pipeline.build` to refresh.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "export"
ILLEGAL = r"[\x00-\x08\x0b\x0c\x0e-\x1f]"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("etender_deals", "icppa_lots"):
        df = pd.read_parquet(SRC / f"{name}.parquet")
        for c in df.columns:
            if isinstance(df[c].dtype, pd.DatetimeTZDtype):
                df[c] = df[c].dt.tz_localize(None)
            elif df[c].dtype == object or pd.api.types.is_string_dtype(df[c]):
                # Excel rejects ASCII control characters found in some company names
                df[c] = df[c].astype("string").str.replace(ILLEGAL, "", regex=True)
        if name == "etender_deals":
            df["lot_url"] = "https://etender.uzex.uz/lot/" + df["trade_id"].astype(str)
        df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
        df.to_excel(OUT / f"{name}.xlsx", index=False, freeze_panes=(1, 0))
        print(f"{name}: {len(df):,} rows -> data/export/{name}.csv, .xlsx")


if __name__ == "__main__":
    main()
