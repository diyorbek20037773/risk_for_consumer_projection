"""Pair history for the lot card: winner + runner-up of this protocol lot, and their PRIOR joint protocol lots.

Only protocol lots with a strictly earlier protocol date are counted, so nothing from the future leaks in.
Committee view: per-lot squares (who won each prior lot) and the runner-up's reserve/win counts.
Commission view: only the neutral count ("these firms bid together N times before").
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

import pandas as pd

from .service import clean
from .store import cache, protocols


@dataclass
class PairIndex:
    trades_of: dict = field(default_factory=dict)      # node_id -> set(trade_id)
    dt: dict = field(default_factory=dict)             # trade_id -> Timestamp
    winner: dict = field(default_factory=dict)         # trade_id -> node_id
    reserve: dict = field(default_factory=dict)        # trade_id -> set(node_id) marked reserve / rank 2
    runner: dict = field(default_factory=dict)         # trade_id -> node_id of rank 2 (or reserve)


def _build() -> PairIndex:
    P = protocols()
    b = P.bids
    ix = PairIndex(trades_of=defaultdict(set), reserve=defaultdict(set))
    if len(b) == 0:
        return ix
    if len(P.lots):
        ix.dt = {int(k): v for k, v in P.lots["protocol_datetime"].items() if pd.notna(v)}
    for tid, g in b.groupby("trade_id"):
        tid = int(tid)
        for n in g["node_id"]:
            ix.trades_of[n].add(tid)
        w = g[g["is_winner"].fillna(False).astype(bool)]
        if len(w) == 0:
            w = g[g["rank"] == 1]
        if len(w):
            ix.winner[tid] = w["node_id"].iloc[0]
        res = g[g["is_reserve"].fillna(False).astype(bool) | (g["rank"] == 2)]
        ix.reserve[tid] = set(res["node_id"])
        r2 = g[g["rank"] == 2]
        if len(r2) == 0:
            r2 = g[g["is_reserve"].fillna(False).astype(bool)]
        if len(r2):
            ix.runner[tid] = r2["node_id"].iloc[0]
        if tid not in ix.dt and g["submitted_at"].notna().any():
            ix.dt[tid] = g["submitted_at"].max()
    return ix


def pair_index() -> PairIndex:
    return cache.derived("pair_index", ("protocol_bids", "protocol_lots", "lot_scores"), _build)


def pair_history(trade_id: int, audience: str = "committee") -> dict:
    ix = pair_index()
    trade_id = int(trade_id)
    a, b = ix.winner.get(trade_id), ix.runner.get(trade_id)
    t0 = ix.dt.get(trade_id)
    if a is None or b is None or a == b or t0 is None:
        return {"available": False, "count": 0}
    joint = (ix.trades_of.get(a, set()) & ix.trades_of.get(b, set())) - {trade_id}
    prior = sorted((t for t in joint if t in ix.dt and ix.dt[t] < t0), key=lambda t: ix.dt[t])
    if audience == "commission":
        return {"available": True, "count": len(prior)}
    items = []
    for t in prior:
        w = ix.winner.get(t)
        items.append({"trade_id": t, "date": clean(ix.dt[t]),
                      "won": "a" if w == a else ("b" if w == b else "other")})
    return {
        "available": True,
        "count": len(prior),
        "a_wins": sum(1 for x in items if x["won"] == "a"),
        "b_wins": sum(1 for x in items if x["won"] == "b"),
        "b_reserve": sum(1 for t in prior if b in ix.reserve.get(t, set())),
        "items": items,
        "as_of": clean(t0),
    }
