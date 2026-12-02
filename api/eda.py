"""/api/eda — EDA summary and protocol risk profiles for the "Ma'lumot tahlili" page.

Mount in api/main.py:  from .eda import router as eda_router; app.include_router(eda_router)
Data: <DATA_DIR>/eda_summary.json (scripts/build_eda_summary.py) and protocol_*_profiles.parquet
(ml/protocol_profiles.py). Names of individuals are masked; commission members are never exposed
(commission profiles use an anonymous composition hash only).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from .masking import alias_for, is_person

router = APIRouter(prefix="/api/eda", tags=["eda"])
ROOT = Path(__file__).resolve().parents[1]


def _dir(name: str) -> Path:
    for d in (Path(os.environ.get("DATA_DIR", ROOT / "data" / "processed")), ROOT / "data" / "demo"):
        if (d / name).exists():
            return d / name
    raise HTTPException(404, f"{name} topilmadi")


@router.get("")
def summary() -> dict:
    return json.loads(_dir("eda_summary.json").read_text(encoding="utf-8"))


def _label(name: str, mask: bool) -> str:
    return alias_for(name) if mask and is_person(name) else name


@router.get("/profiles")
def profiles(mask: bool = Query(True), limit: int = Query(20, le=100)) -> dict:
    firms = pd.read_parquet(_dir("protocol_firm_profiles.parquet"))
    pairs = pd.read_parquet(_dir("protocol_pair_profiles.parquet"))
    comm = pd.read_parquet(_dir("protocol_commission_profiles.parquet"))
    pr = firms[firms.perennial_runner_up].sort_values("reserve", ascending=False).head(limit)
    fl = firms[firms.filler_bidder].sort_values("disq", ascending=False).head(limit)
    cp = pairs[pairs.cover_pair].sort_values("co_bids", ascending=False).head(limit) if len(pairs) else pairs
    cc = comm[comm.commission_concentration].sort_values("lots", ascending=False).head(limit)
    return {
        "perennial_runner_up": [{"firm": _label(r.firm, mask), "lots": int(r.lots), "reserve": int(r.reserve), "wins": int(r.wins)}
                                for r in pr.itertuples()],
        "filler_bidder": [{"firm": _label(r.firm, mask), "lots": int(r.lots), "disqualified": int(r.disq),
                           "top_reason": r.top_reason} for r in fl.itertuples()],
        "cover_pairs": [{"pair": " | ".join(_label(x, mask) for x in r.pair.split(" | ")), "co_bids": int(r.co_bids),
                         "winner": _label(r.winner, mask), "median_gap": float(r.median_gap)} for r in cp.itertuples()],
        "commission_concentration": [{"commission_id": f"K-{r.composition}", "lots": int(r.lots),
                                      "top_winner_share": float(r.top_winner_share)} for r in cc.itertuples()],
        "note": "Xavf signallari, ayblov emas. Komissiya tarkibi faqat anonim ID bilan ko'rsatiladi.",
    }
