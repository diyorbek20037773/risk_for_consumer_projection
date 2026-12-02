"""Refusal -> reserve-winner hand-off chains (method from the research session, reproduced here).

  python -m ml.refusal_chains

A lot refused by its winner appears in DealsList as 2+ deal rows with the same trade_id /
lot_number, different deal_id, protocol_date and winner. Sorted by protocol_date: if row i has
deal_status "Етказиб берувчи томонидан рад етилган" (refused by the supplier), then
refuser = row i winner, taker = row i+1 winner. Customer refusals and cancellations are excluded.

Outputs data/processed/refusal_pairs.parquet (one row per hand-off) and prints network stats.
These are risk signals for review, not findings of collusion.
"""
from __future__ import annotations

from pathlib import Path

import networkx as nx
import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed"
REF = "Етказиб берувчи томонидан рад етилган"


def build_pairs(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["firm"] = d.winner_stir.fillna(d.winner_name).astype(str)
    multi = d[d.trade_id.duplicated(keep=False)].sort_values(["trade_id", "protocol_date", "deal_id"])
    rows = []
    for tid, g in multi.groupby("trade_id"):
        r = g.to_dict("records")
        for a, b in zip(r, r[1:]):
            if a["deal_status"] == REF and a["firm"] != b["firm"]:
                rows.append({
                    "trade_id": tid, "lot_number": a["lot_number"], "customer_stir": a["customer_stir"],
                    "refuser": a["firm"], "refuser_name": a["winner_name"],
                    "taker": b["firm"], "taker_name": b["winner_name"],
                    "refused_at": a["protocol_date"], "taken_at": b["protocol_date"],
                    "refuser_price": a["contract_amount"], "taker_price": b["contract_amount"],
                })
    p = pd.DataFrame(rows)
    if not p.empty:
        p["price_change"] = p.taker_price / p.refuser_price - 1
    return p


def main() -> None:
    d = pd.read_parquet(P / "etender_deals.parquet")
    print("deal_status values:", d.deal_status.value_counts().head(8).to_dict())
    p = build_pairs(d)
    p.to_parquet(P / "refusal_pairs.parquet", index=False)
    print(f"supplier-refused lots with a hand-off: {p.trade_id.nunique():,}")
    if p.empty:
        return
    pair_n = p.groupby(["refuser", "taker"]).size()
    rep = pair_n[pair_n >= 2]
    print(f"refuser->taker pairs repeated >=2: {len(rep):,} (covering {int(rep.sum()):,} hand-offs)")
    # DealsList usually repeats the original award amount on the re-award row (~85% identical),
    # so this is NOT the real price change; the real one comes from protocols (reserve bid vs refused bid).
    print(f"DealsList price change refuser->taker (artifact, not real price): median {p.price_change.median():+.1%}")

    g = nx.DiGraph()
    for (a, b), w in pair_n.items():
        g.add_edge(a, b, weight=int(w))
    recip = {tuple(sorted((a, b))) for a, b in g.edges if g.has_edge(b, a)}
    print(f"reciprocal pairs (A->B and B->A): {len(recip):,}")
    cycles = [c for c in nx.simple_cycles(g, length_bound=4) if len(c) >= 3]
    print(f"closed loops of 3-4 firms: {len(cycles):,}")
    gr = nx.DiGraph([e for e in g.edges if g.edges[e]["weight"] >= 2])
    comps = [c for c in nx.weakly_connected_components(gr) if len(c) >= 2]
    lots = p[p.refuser.isin(set().union(*comps)) & p.taker.isin(set().union(*comps))] if comps else p.iloc[:0]
    print(f"groups linked by repeated hand-offs: {len(comps):,}, lots {lots.trade_id.nunique():,}, "
          f"value of lots handed off {lots.taker_price.sum() / 1e9:,.0f} mlrd so'm")


if __name__ == "__main__":
    main()
