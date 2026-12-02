"""INN risk profile — each firm's history of risk events over time (strictly prior use).

  python -m ml.inn_profile

Events (date, firm, type), built from public data only:
  reserve_no_win        firm was reserve winner (2nd) in a protocol lot it did not win
  cover_pair            firm was the loser in a winner–loser pair with gap <= 5% (protocol)
  decorative_bid        firm lost with a bid >= 99% of the start price (protocol)
  handoff_refuser       firm refused a won lot which then went to the reserve winner (DealsList)
  handoff_taker         firm took a lot refused by another firm (DealsList)
  qual_tax_debt / qual_mib_debt / qual_bankruptcy / qual_unscrupulous
                        firm failed that qualification check in a protocol (only reasons that state
                        an actual debt/registration count as 'hard'; missing documents are ignored)
Firm key = normalised company name (protocol bidders have no STIR; names are matched consistently).
Outputs (data/processed/): inn_events.parquet, inn_profiles.parquet (current profile per firm).
`prior_event_counts(lots)` returns, for each lot, how many DISTINCT prior events its firms had
before the lot date — used by ml/engine_v2.py as the `inn_history` signal.
"""
from __future__ import annotations

import bisect
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed"
HARD = {
    "tax_debt": re.compile(r"(қарз|карз|qarz).{0,30}(мавжуд|mavjud|бор|bor)|мавжуд.{0,20}(қарз|карз)", re.I),
    "mib_court_debt": re.compile(r"(қарз|карз|qarz|мажбурият|majburiyat).{0,40}(мавжуд|mavjud|бажарилмаган|bajarilmagan)", re.I),
    "bankruptcy": re.compile(r"(банкрот|bankrot).{0,40}(мавжуд|mavjud|жорий|joriy|қўзғатилган)", re.I),
    "unscrupulous_register": re.compile(r"(реестр|reestr|reyestr).{0,40}(киритилган|kiritilgan|қайд|qayd|мавжуд|mavjud)", re.I),
}
QUAL_EVENT = {"tax_debt": "qual_tax_debt", "mib_court_debt": "qual_mib_debt", "bankruptcy": "qual_bankruptcy",
              "unscrupulous_register": "qual_unscrupulous"}
EVENT_UZ = {
    "reserve_no_win": "zaxira g'olib bo'lgan, lekin yutmagan", "cover_pair": "g'olibdan ≤5% qimmat taklif bergan (juftlik)",
    "decorative_bid": "boshlang'ich narxga teng taklif bilan yutqazgan", "handoff_refuser": "yutgan lotidan voz kechgan",
    "handoff_taker": "boshqa firma voz kechgan lotni olgan", "qual_tax_debt": "soliq qarzi tufayli malakadan o'tmagan",
    "qual_mib_debt": "MIB qarzi tufayli malakadan o'tmagan", "qual_bankruptcy": "bankrotlik tufayli malakadan o'tmagan",
    "qual_unscrupulous": "insofsizlar reyestrida bo'lgani uchun malakadan o'tmagan",
}


def norm(s) -> pd.Series:
    s = pd.Series(s)
    return (s.fillna("").astype(str).str.upper().str.replace(r"[\"'`«»“”]", "", regex=True)
            .str.replace(r"\b(MCHJ|MChJ|OOO|ООО|XK|ХК|AJ|АЖ|DUK|ДУК|LLC)\b", " ", regex=True)
            .str.replace(r"\s+", " ", regex=True).str.strip())


def build_events() -> pd.DataFrame:
    ev = []
    lots = pd.read_parquet(P / "protocol_lots.parquet")[["trade_id", "protocol_datetime", "start_amount"]]
    bids = pd.read_parquet(P / "protocol_bids.parquet").merge(lots, on="trade_id", how="left")
    bids["firm"] = norm(bids.bidder_name).to_numpy()
    q = bids[bids.qualified.fillna(False) & bids.price_total.notna()]
    for tid, g in q.groupby("trade_id"):
        d = g.protocol_datetime.iloc[0]
        st = g.start_amount.iloc[0]
        w = g[g.is_winner.fillna(False)]
        wp = w.price_total.iloc[0] if len(w) else np.nan
        for r in g[~g.is_winner.fillna(False)].itertuples():
            if r.is_reserve:
                ev.append((d, r.firm, "reserve_no_win", tid))
            if pd.notna(wp) and wp and r.price_total / wp - 1 <= 0.05:
                ev.append((d, r.firm, "cover_pair", tid))
            if st and r.price_total / st >= 0.99:
                ev.append((d, r.firm, "decorative_bid", tid))
    qp = P / "protocol_qualification.parquet"
    if qp.exists():
        qu = pd.read_parquet(qp).merge(lots[["trade_id", "protocol_datetime"]], on="trade_id", how="left")
        qu = qu[~qu.passed.fillna(True) & qu.requirement_type.isin(list(HARD))]
        for r in qu.itertuples():
            if HARD[r.requirement_type].search(str(r.reason or "")):
                ev.append((r.protocol_datetime, norm([r.bidder_name]).iat[0], QUAL_EVENT[r.requirement_type], r.trade_id))
    rp = pd.read_parquet(P / "refusal_pairs.parquet")
    for r in rp.itertuples():
        ev.append((r.refused_at, norm([r.refuser_name]).iat[0], "handoff_refuser", r.trade_id))
        ev.append((r.taken_at, norm([r.taker_name]).iat[0], "handoff_taker", r.trade_id))
    e = pd.DataFrame(ev, columns=["date", "firm", "event", "trade_id"])
    e["date"] = pd.to_datetime(e.date)
    return e[e.firm != ""].drop_duplicates()


def prior_event_counts(lots: pd.DataFrame, events: pd.DataFrame, firms_col: str = "firms") -> pd.Series:
    """lots: columns date, trade_id, <firms_col> (iterable of firm keys). Counts distinct prior events
    (date strictly earlier, different trade) of the lot's firms."""
    by_firm = defaultdict(list)
    for r in events.sort_values("date").itertuples():
        by_firm[r.firm].append((r.date, r.trade_id))
    dates = {f: [x[0] for x in v] for f, v in by_firm.items()}
    out = []
    for r in lots.itertuples():
        n = 0
        for f in getattr(r, firms_col):
            if f in dates:
                k = bisect.bisect_left(dates[f], r.date)
                n += sum(1 for d, t in by_firm[f][:k] if t != r.trade_id)
        out.append(n)
    return pd.Series(out, index=lots.index)


def main() -> None:
    e = build_events()
    e.to_parquet(P / "inn_events.parquet", index=False)
    deals = pd.read_parquet(P / "etender_deals.parquet", columns=["winner_name", "winner_stir"])
    deals["firm"] = norm(deals.winner_name).to_numpy()
    stir = deals.dropna(subset=["winner_stir"]).drop_duplicates("firm").set_index("firm").winner_stir
    prof = e.pivot_table(index="firm", columns="event", values="trade_id", aggfunc="nunique", fill_value=0)
    prof["events_total"] = prof.sum(axis=1)
    prof["first_event"] = e.groupby("firm").date.min()
    prof["last_event"] = e.groupby("firm").date.max()
    prof["stir"] = prof.index.map(stir)
    prof["inn_risk_index"] = (100 * (1 - np.exp(-prof.events_total / 4))).round().astype(int)
    prof = prof.reset_index().sort_values("events_total", ascending=False)
    prof.to_parquet(P / "inn_profiles.parquet", index=False)
    print(f"events: {len(e):,} ({e.event.value_counts().to_dict()})")
    print(f"firms with >=1 event: {len(prof):,}; with >=3 events: {(prof.events_total >= 3).sum():,}; "
          f"STIR matched: {prof.stir.notna().mean():.0%}")


if __name__ == "__main__":
    main()
