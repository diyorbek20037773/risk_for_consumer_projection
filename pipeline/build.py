"""Build clean parquet tables from cached raw responses.

  python -m pipeline.build

Outputs (data/processed/):
  etender_deals.parquet  one row per completed deal (deduplicated by deal_id)
  icppa_lots.parquet     one row per lot (deduplicated by lotId)
Safe to re-run while scrapers are still running (uses whatever is cached).
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"


def _read_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_etender_deals() -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(str(RAW / "etender" / "deals" / "rows_*.json"))):
        rows.extend(_read_json(f))
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    keep = {
        "deal_id": "deal_id", "trade_id": "trade_id", "display_no": "lot_number",
        "deal_date": "protocol_date", "start_cost": "start_amount", "deal_cost": "contract_amount",
        "currency_name": "currency", "participants_count": "n_participants",
        "customer_name": "customer_name", "customer_inn": "customer_stir",
        "customer_type_name": "customer_type", "provider_name": "winner_name",
        "provider_inn": "winner_stir", "category_name": "title",
        "deal_status_name": "deal_status", "is_local_manufacturs": "local_producer",
    }
    df = df[list(keep)].rename(columns=keep)
    df = df.drop_duplicates("deal_id")
    df["protocol_date"] = pd.to_datetime(df["protocol_date"], errors="coerce")
    df["price_drop"] = (df.start_amount - df.contract_amount) / df.start_amount
    df["source"] = "etender"
    return df


def build_icppa_lots() -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob(str(RAW / "icppa" / "lots" / "*" / "page_*.json"))):
        rows.extend(_read_json(f).get("content", []))
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.drop(columns=["lotStatuses"], errors="ignore").drop_duplicates("lotId")
    # Amounts appear to be in tiyin (1/100 so'm) — verified against a known 4 100 000 so'm example.
    for c in ("startSumma", "contractSumma"):
        df[c + "_som"] = df[c] / 100
    for c in ("date", "startDate", "regDate", "contractDate"):
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df["price_drop"] = (df.startSumma - df.contractSumma) / df.startSumma
    df["source"] = "icppa"
    return df


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("etender_deals", build_etender_deals), ("icppa_lots", build_icppa_lots)):
        df = fn()
        df.to_parquet(OUT / f"{name}.parquet", index=False)
        print(f"{name}: {len(df):,} rows -> data/processed/{name}.parquet")


if __name__ == "__main__":
    main()
