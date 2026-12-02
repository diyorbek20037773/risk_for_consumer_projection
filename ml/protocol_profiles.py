"""Risk profiles built from protocol (bayonnoma) data.

  python -m ml.protocol_profiles

DESCRIPTIVE ONLY (red-team review 2026-12-02): these profiles are computed over the WHOLE protocol sample at once
(look-ahead: a firm's later lots count too). They are for EDA tables and profile pages, never for the score.
The score uses the prior-only, day-level versions in ml/engine_v2.py (e.g. perennial there = >= 3 prior protocol
participations, >= 2 prior reserve-winner positions, and a binomial test of its wins, p < 0.05).

Profiles (each is a risk SIGNAL for review, never an accusation):
  P1 perennial_runner_up     firm is reserve winner in >= 3 lots and never wins (supplier–supplier)
  P2 filler_bidder           firm disqualified in >= 2 lots (often the same reason)         (customer side, B8)
  P3 cover_pair              pair co-bids >= 2 times, the same firm always wins, loser within 5% above (A1)
  P4 subjective_decides      winner was NOT the cheapest qualified bid; tech score decided  (customer side, B8)
  P5 commission_concentration same commission composition (anonymous hash) -> one supplier wins >= 50% of its lots,
                              with >= 3 lots (customer side, B10). Names are never stored or shown.
  P6 fast_submissions        two bids submitted <= 10 minutes apart (A7)
  P7 loser_at_start          losing bid >= 99% of the start price (A1; common in UZ — weak alone)
  P8 vat_anomaly             VAT between 0 and 1% of the price — possible careless filling (A1, YHXX case)
Routing: A = supplier–supplier (commission sees it), B = customer–supplier (Committee only).

Outputs (data/processed/): protocol_lot_profiles.parquet, protocol_firm_profiles.parquet,
protocol_pair_profiles.parquet, protocol_commission_profiles.parquet; prints a summary.
"""
from __future__ import annotations

import hashlib
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed"
ROUTE = {"perennial_runner_up": "A", "cover_pair": "A", "fast_submissions": "A", "loser_at_start": "A",
         "vat_anomaly": "A", "filler_bidder": "B", "subjective_decides": "B", "commission_concentration": "B"}


def norm(s: pd.Series) -> pd.Series:
    return (s.fillna("").str.upper().str.replace(r"[\"'`«»“”]", "", regex=True)
            .str.replace(r"\s+", " ", regex=True).str.strip())


def main() -> None:
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    lots = pd.read_parquet(P / "protocol_lots.parquet")
    com = pd.read_parquet(P / "protocol_commission.parquet")
    bids["firm"] = norm(bids.bidder_name)
    q = bids[bids.qualified.fillna(False)]

    # ---------------- firm profiles
    firm = bids.groupby("firm").agg(lots=("trade_id", "nunique"), wins=("is_winner", "sum"),
                                    reserve=("is_reserve", "sum"),
                                    disq=("qualified", lambda x: int((~x.fillna(False)).sum())),
                                    top_reason=("disqualify_reason", lambda x: x.dropna().str[:80].mode().iat[0]
                                                if x.notna().any() else None))
    firm["perennial_runner_up"] = (firm.reserve >= 3) & (firm.wins == 0)
    firm["filler_bidder"] = firm.disq >= 2
    firm = firm.reset_index()

    # ---------------- lot-level flags
    start = lots.set_index("trade_id").start_amount
    rows = []
    for tid, g in q.groupby("trade_id"):
        g = g.sort_values("price_total")
        w = g[g.is_winner.fillna(False)]
        losers = g[~g.is_winner.fillna(False)]
        times = g.submitted_at.dropna().sort_values()
        min_gap = times.diff().dt.total_seconds().div(60).min() if len(times) > 1 else np.nan
        st = start.get(tid, np.nan)
        cheapest = g.price_total.min()
        vat_r = (g.vat / g.price_no_vat).replace([np.inf, -np.inf], np.nan)
        rows.append({
            "trade_id": tid,
            "subjective_decides": bool(len(w) and w.price_total.iloc[0] > cheapest + 1e-6),
            "fast_submissions": bool(min_gap <= 10) if pd.notna(min_gap) else False,
            "loser_at_start": bool(len(losers) and st and (losers.price_total / st >= 0.99).any()),
            "vat_anomaly": bool(((vat_r > 0) & (vat_r < 0.01)).any()),
            "min_gap_min": min_gap,
        })
    lot = pd.DataFrame(rows)
    lot_firms = bids.groupby("trade_id").firm.apply(set)
    pr_firms = set(firm.loc[firm.perennial_runner_up, "firm"])
    fill_firms = set(firm.loc[firm.filler_bidder, "firm"])
    lot["perennial_runner_up"] = lot.trade_id.map(lambda t: bool(lot_firms.get(t, set()) & pr_firms))
    lot["filler_bidder"] = lot.trade_id.map(lambda t: bool(lot_firms.get(t, set()) & fill_firms))

    # ---------------- pair profiles (cover bidding)
    prs = []
    for tid, g in q.groupby("trade_id"):
        if len(g) < 2:
            continue
        for (_, a), (_, b) in combinations(g.iterrows(), 2):
            if a.is_winner == b.is_winner:
                continue
            win, los = (a, b) if a.is_winner else (b, a)
            gap = los.price_total / win.price_total - 1 if win.price_total else np.nan
            prs.append({"trade_id": tid, "winner": win.firm, "loser": los.firm, "gap": gap})
    pp = pd.DataFrame(prs)
    if len(pp):
        pp["pair"] = pp.apply(lambda r: " | ".join(sorted([r.winner, r.loser])), axis=1)
        pair = pp.groupby("pair").agg(co_bids=("trade_id", "nunique"), distinct_winners=("winner", "nunique"),
                                      winner=("winner", lambda x: x.mode().iat[0]),
                                      max_gap=("gap", "max"), median_gap=("gap", "median")).reset_index()
        pair["cover_pair"] = (pair.co_bids >= 2) & (pair.distinct_winners == 1) & (pair.max_gap <= 0.05)
        cover_lots = set(pp[pp.pair.isin(pair.loc[pair.cover_pair, "pair"])].trade_id)
    else:
        pair, cover_lots = pd.DataFrame(), set()
    lot["cover_pair"] = lot.trade_id.isin(cover_lots)

    # ---------------- commission composition profiles (anonymous)
    voting = com[com.role.isin(["Komissiya raisi", "Komissiya a'zosi"])]
    comp = voting.groupby("trade_id").full_name.apply(lambda s: hashlib.sha256("|".join(sorted(norm(s))).encode()).hexdigest()[:10])
    winners = lots.set_index("trade_id").winner_name.pipe(norm)
    cc = pd.DataFrame({"composition": comp, "winner": winners.reindex(comp.index)}).dropna()
    cagg = cc.groupby("composition").agg(lots=("winner", "size"), top_winner_share=("winner", lambda x: x.value_counts(normalize=True).iat[0]),
                                         distinct_winners=("winner", "nunique")).reset_index()
    cagg["commission_concentration"] = (cagg.lots >= 3) & (cagg.top_winner_share >= 0.5)
    conc = set(cagg.loc[cagg.commission_concentration, "composition"])
    dissent = com.vote.isin(["Rozi emas", "Betaraf"]).groupby(com.trade_id).any()
    lot["commission_concentration"] = lot.trade_id.map(lambda t: comp.get(t) in conc)
    lot["commission_dissent"] = lot.trade_id.map(dissent).fillna(False)
    lot["commission_id"] = lot.trade_id.map(comp)

    flags = list(ROUTE)
    lot["n_flags"] = lot[flags].sum(axis=1)
    lot["route"] = lot.apply(lambda r: "B" if any(r[f] for f in flags if ROUTE[f] == "B") else ("A" if r.n_flags else "-"), axis=1)

    lot.to_parquet(P / "protocol_lot_profiles.parquet", index=False)
    firm.to_parquet(P / "protocol_firm_profiles.parquet", index=False)
    pair.to_parquet(P / "protocol_pair_profiles.parquet", index=False)
    cagg.to_parquet(P / "protocol_commission_profiles.parquet", index=False)

    tg = pd.read_csv(Path(__file__).resolve().parents[1] / "data/raw/etender/protocols/_targets.csv").set_index("trade_id").group
    lot["group"] = lot.trade_id.map(tg).fillna("other")
    print(f"lots profiled: {len(lot)}; firms: {len(firm)}; pairs: {len(pair)}; commission compositions: {len(cagg)}")
    print(f"perennial runner-up firms: {int(firm.perennial_runner_up.sum())}; filler firms: {int(firm.filler_bidder.sum())}; "
          f"cover pairs: {int(pair.cover_pair.sum()) if len(pair) else 0}; concentrated commissions: {int(cagg.commission_concentration.sum())}; "
          f"lots with a dissenting vote: {int(lot.commission_dissent.sum())}")
    tab = lot.groupby("group")[flags].mean().T
    print("\nflag share by sample group (random = baseline):")
    print((tab * 100).round(1).to_string())


if __name__ == "__main__":
    main()
