"""EDA v2: protocol (bid-level) data + external labelled cartel datasets.

  python scripts/eda_protocols.py            (after: python -m pipeline.protocols --jobs 4)

Part A compares the protocol sample groups (random / suspicious / control) on screens that are
NOT used to select the groups (selection used only n_participants and price drop), so the
comparison is not circular: loser bid / start price, minimum submission gap, identical tech
scores, identical totals, VAT anomaly, disqualification share, recurring runner-up.
Part B profiles the external labelled datasets (feature types, label balance, which screens
separate cartel from non-cartel), to plan the train/test step.
Writes a markdown summary to docs/eda_v2.md.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
EXT = ROOT / "data" / "external"
out: list[str] = []


def emit(s: str = "") -> None:
    print(s)
    out.append(s)


def pct(x: float) -> str:
    return "—" if pd.isna(x) else f"{100 * x:.1f}%"


def lot_screens(bids: pd.DataFrame, lots: pd.DataFrame) -> pd.DataFrame:
    q = bids[bids.qualified.fillna(False)].copy()
    rows = []
    for tid, g in q.groupby("trade_id"):
        g = g.sort_values("price_total")
        prices = g.price_total.dropna().to_numpy(float)
        start = lots.loc[tid, "start_amount"] if tid in lots.index else np.nan
        losers = g[~g.is_winner.fillna(False)]
        times = g.submitted_at.dropna().sort_values()
        gaps = times.diff().dt.total_seconds().div(60).dropna()
        ts = g.tech_score.dropna()
        vat_ratio = (g.vat / g.price_no_vat).replace([np.inf, -np.inf], np.nan)
        rows.append({
            "trade_id": tid,
            "n_qualified": len(g),
            "loser_to_start": (losers.price_total.min() / start) if len(losers) and start else np.nan,
            "winner_to_start": (g.price_total.min() / start) if start else np.nan,
            "gap_1_2": (prices[1] / prices[0] - 1) if len(prices) >= 2 and prices[0] else np.nan,
            "cv": (prices.std(ddof=1) / prices.mean()) if len(prices) >= 2 else np.nan,
            "identical_totals": int(len(prices) >= 2 and len(np.unique(np.round(prices, 0))) < len(prices)),
            "identical_tech": int(len(ts) >= 2 and ts.nunique() < len(ts)),
            "min_gap_min": gaps.min() if len(gaps) else np.nan,
            "vat_anomaly": int(((vat_ratio > 0) & (vat_ratio < 0.01)).any()),
        })
    s = pd.DataFrame(rows).set_index("trade_id")
    disq = bids.groupby("trade_id").qualified.apply(lambda x: (~x.fillna(False)).mean())
    s["disqualified_share"] = disq
    return s


def part_a() -> None:
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    lots = pd.read_parquet(P / "protocol_lots.parquet").set_index("trade_id")
    tg = pd.read_csv(ROOT / "data" / "raw" / "etender" / "protocols" / "_targets.csv").set_index("trade_id")
    emit("## A. Bayonnomalar (taklif darajasi)")
    emit(f"Parsed lots: {lots.parse_ok.sum()} / {len(lots)}; bids: {len(bids):,}")
    s = lot_screens(bids, lots)
    s["group"] = tg.reindex(s.index).group.fillna("other")
    # recurring runner-up: firms that are reserve winner in >=3 lots and never winner in the sample
    rr = bids.groupby("bidder_name").agg(reserve=("is_reserve", "sum"), wins=("is_winner", "sum"))
    perennial = set(rr[(rr.reserve >= 3) & (rr.wins == 0)].index)
    lot_has_pr = bids[bids.bidder_name.isin(perennial)].trade_id.unique()
    s["perennial_runner_up"] = s.index.isin(lot_has_pr).astype(int)
    emit(f"Firms that are reserve winner in >=3 lots and never win (in this sample): {len(perennial)}")
    emit("")
    agg = s.groupby("group").agg(
        lots=("n_qualified", "size"),
        loser_99_100=("loser_to_start", lambda x: (x >= 0.99).mean()),
        median_gap_1_2=("gap_1_2", "median"),
        identical_totals=("identical_totals", "mean"),
        identical_tech=("identical_tech", "mean"),
        bids_within_10min=("min_gap_min", lambda x: (x <= 10).mean()),
        median_min_gap_min=("min_gap_min", "median"),
        vat_anomaly=("vat_anomaly", "mean"),
        disqualified_share=("disqualified_share", "mean"),
        perennial_runner_up=("perennial_runner_up", "mean"),
    )
    emit("| Guruh | Lotlar | Yutqazgan narx ≥ 99% boshlang'ich | 1-2 o'rin farqi (mediana) | Bir xil jami narx | Bir xil texnik ball | Takliflar ≤ 10 daq farq | Min. farq (mediana, daq) | QQS anomaliyasi | Chetlatilganlar ulushi | Doimiy 2-o'rin ishtirokida |")
    emit("|---|---|---|---|---|---|---|---|---|---|---|")
    for g, r in agg.iterrows():
        emit(f"| {g} | {int(r.lots)} | {pct(r.loser_99_100)} | {pct(r.median_gap_1_2)} | {pct(r.identical_totals)} | "
             f"{pct(r.identical_tech)} | {pct(r.bids_within_10min)} | {r.median_min_gap_min:,.0f} | {pct(r.vat_anomaly)} | "
             f"{pct(r.disqualified_share)} | {pct(r.perennial_runner_up)} |")
    emit("")
    emit("Feature turlari (bayonnoma): numerical — loser_to_start, winner_to_start, gap_1_2, cv, min_gap_min, "
         "disqualified_share, n_qualified; binary — identical_totals, identical_tech, vat_anomaly, perennial_runner_up; "
         "categorical — eval_method (ball/narx), customer_type, region (icppa join).")
    s.to_parquet(P / "protocol_lot_screens.parquet")


def part_b() -> None:
    emit("")
    emit("## B. Tashqi labelli datasetlar")
    iw = EXT / "imhof_wallimann"
    frames = []
    for f in ("Japanesedata.csv", "Swissdata.csv", "Italiandata.csv"):
        p = iw / f
        if p.exists():
            frames.append(pd.read_csv(p, sep=None, engine="python"))
    if frames:
        d = pd.concat(frames, ignore_index=True).dropna(subset=["cartelperiod"])
        emit(f"Imhof & Wallimann: {len(d):,} rows; numerical features: {d.select_dtypes('number').shape[1] - 1}; categorical: Country")
        emit("| Davlat | Qatorlar | Kartel ulushi |")
        emit("|---|---|---|")
        for c, g in d.groupby("Country"):
            emit(f"| {c} | {len(g):,} | {pct(g.cartelperiod.mean())} |")
        emit("")
        emit("Kartel va kartel bo'lmagan guruhlar mediana farqi (ajratuvchi screenlar):")
        emit("| Screen | Kartel emas (mediana) | Kartel (mediana) |")
        emit("|---|---|---|")
        for col in ("mean3cvbid", "mean3Spread", "mean3RDnorm", "mean3Diffperc", "mean3skew1", "mean3Kolmo_stat"):
            if col in d:
                m = d.groupby("cartelperiod")[col].median()
                emit(f"| {col} | {m.get(0, np.nan):.4f} | {m.get(1, np.nan):.4f} |")
    gp = EXT / "gti_cartels" / "GTI_labelled_cartel_data_NOV2023.csv"
    if gp.exists():
        g = pd.read_csv(gp)
        num = g.select_dtypes("number").columns.difference(["is_cartel", "tender_year"])
        emit("")
        emit(f"GTI: {len(g):,} contracts, {g.country.nunique()} countries, {g.cartel_id.nunique()} cartel ids, "
             f"cartel share {pct(g.is_cartel.mean())}; numerical features {len(num)}, categorical: country, cpv2_smp, buyer_id, bidder_id")
        emit("| Feature | Kartel emas (mediana) | Kartel (mediana) | Bo'sh qiymat |")
        emit("|---|---|---|---|")
        for col in ("lot_bidscount", "singleb_avg", "relative_value", "bid_issubcontracted_avg",
                    "buyer_avg_bidder_yearly", "contract_count_bidder_yearly", "MAD_buyer"):
            if col in g:
                m = g.groupby("is_cartel")[col].median()
                emit(f"| {col} | {m.get(0, np.nan):.3f} | {m.get(1, np.nan):.3f} | {pct(g[col].isna().mean())} |")


if __name__ == "__main__":
    emit("# EDA v2 — bayonnomalar va labelli datasetlar")
    emit("")
    emit("Avtomatik yaratilgan: `python scripts/eda_protocols.py`. Barcha raqamlar xavf signallari bo'yicha statistika, ayblov emas.")
    emit("")
    part_a()
    part_b()
    (ROOT / "docs" / "eda_v2.md").write_text("\n".join(out) + "\n", encoding="utf-8")
