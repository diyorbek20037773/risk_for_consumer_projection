"""Collect EDA results into one JSON for the dashboard "Ma'lumot tahlili" page.

  python scripts/build_eda_summary.py        -> data/processed/eda_summary.json

Every number comes from data/processed/*.parquet, data/external/*.csv or docs/benchmark.md
(re-run after the pipeline, the protocol profiles or the benchmark change).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
EXT = ROOT / "data" / "external"


def r(x, n=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def main() -> None:
    out: dict = {"generated_from": "scripts/build_eda_summary.py"}
    e = pd.read_parquet(P / "etender_deals.parquet")
    u = e[e.currency == "Сум"]
    i = pd.read_parquet(P / "icppa_lots.parquet")
    out["volumes"] = {
        "etender_deals": int(len(e)), "etender_total_on_site": 165427,
        "etender_from": str(e.protocol_date.min().date()), "etender_to": str(e.protocol_date.max().date()),
        "icppa_lots": int(len(i)), "icppa_from": str(i.date.min().date()), "icppa_to": str(i.date.max().date()),
        "protocols": int(len(pd.read_parquet(P / "protocol_lots.parquet"))),
        "protocol_bids": int(len(pd.read_parquet(P / "protocol_bids.parquet"))),
    }
    vc = u.n_participants.clip(upper=6).value_counts().sort_index()
    out["participants_distribution"] = [{"n": ("6+" if k == 6 else int(k)), "lots": int(v), "share": r(v / vc.sum())} for k, v in vc.items()]
    curve = u.groupby(u.n_participants.clip(upper=8)).price_drop.agg(["size", "median", lambda s: (s < 0.01).mean()])
    out["competition_curve"] = [{"n": ("8+" if k == 8 else int(k)), "lots": int(row["size"]), "median_drop": r(row["median"]),
                                 "share_drop_lt_1pct": r(row["<lambda_0>"])} for k, row in curve.iterrows()]
    m = u.groupby(u.protocol_date.dt.to_period("M")).size()
    out["monthly_deals"] = [{"month": str(k), "lots": int(v)} for k, v in m.items()]
    out["icppa_by_type"] = [{"type": t, "lots": int(len(g)), "median_drop": r(g.price_drop.median()),
                             "has_contract": r(g.contractSumma.notna().mean())} for t, g in i.groupby("purchaseType")]
    out["icppa_by_region"] = [{"region": k or "Hudud ko'rsatilmagan", "lots": int(v)}
                              for k, v in i.regionName.fillna("").value_counts().items()]

    # protocol sample groups vs random baseline
    scr = pd.read_parquet(P / "protocol_lot_screens.parquet")
    prof = pd.read_parquet(P / "protocol_lot_profiles.parquet").set_index("trade_id")
    tg = pd.read_csv(ROOT / "data/raw/etender/protocols/_targets.csv").set_index("trade_id").group
    scr = scr.join(prof.drop(columns=[c for c in prof.columns if c in scr.columns]), how="left")
    scr["group"] = scr.index.map(tg).fillna("other")
    flags = ["perennial_runner_up", "cover_pair", "commission_concentration", "subjective_decides",
             "fast_submissions", "loser_at_start", "filler_bidder", "vat_anomaly"]
    groups = [g for g in ("random", "suspicious", "control") if g in set(scr.group)]
    out["protocol_groups"] = {
        "groups": {g: int((scr.group == g).sum()) for g in groups},
        "flags": [{"flag": f, **{g: r(scr.loc[scr.group == g, f].astype(float).mean()) for g in groups}} for f in flags],
        "qualified_bids": {g: {str(k): r(v) for k, v in scr.loc[scr.group == g, "n_qualified"].clip(upper=4)
                               .value_counts(normalize=True).sort_index().items()} for g in groups},
    }
    firms = pd.read_parquet(P / "protocol_firm_profiles.parquet")
    pairs = pd.read_parquet(P / "protocol_pair_profiles.parquet")
    comm = pd.read_parquet(P / "protocol_commission_profiles.parquet")
    out["protocol_profiles"] = {
        "firms": int(len(firms)), "perennial_runner_up_firms": int(firms.perennial_runner_up.sum()),
        "filler_firms": int(firms.filler_bidder.sum()), "pairs": int(len(pairs)),
        "cover_pairs": int(pairs.cover_pair.sum()) if len(pairs) else 0,
        "commission_compositions": int(len(comm)), "concentrated_commissions": int(comm.commission_concentration.sum()),
    }

    # external labelled datasets
    fr = [pd.read_csv(EXT / "imhof_wallimann" / f, sep=None, engine="python") for f in ("Japanesedata.csv", "Swissdata.csv", "Italiandata.csv")]
    iw = pd.concat(fr, ignore_index=True).dropna(subset=["cartelperiod"])
    g = pd.read_csv(EXT / "gti_cartels" / "GTI_labelled_cartel_data_NOV2023.csv")
    out["external"] = {
        "imhof": [{"country": c, "rows": int(len(x)), "cartel_share": r(x.cartelperiod.mean())} for c, x in iw.groupby("Country")],
        "imhof_screens": [{"screen": s, "non_cartel": r(iw.loc[iw.cartelperiod == 0, s].median()), "cartel": r(iw.loc[iw.cartelperiod == 1, s].median())}
                          for s in ("mean3cvbid", "mean3Spread", "mean3Diffperc", "mean3Kolmo_stat")],
        "gti": {"rows": int(len(g)), "countries": int(g.country.nunique()), "cartel_cases": int(g.cartel_id.nunique()),
                "cartel_share": r(g.is_cartel.mean())},
    }

    # benchmark tables parsed from docs/benchmark.md
    bm, cur = [], None
    for line in (ROOT / "docs" / "benchmark.md").read_text(encoding="utf-8").splitlines():
        h = re.match(r"\*\*(.+)\*\*$", line.strip())
        if h:
            cur = {"title": h.group(1), "rows": []}
            bm.append(cur)
        elif cur is not None and line.startswith("| ") and not line.startswith("| Model") and not line.startswith("|---"):
            c = [x.strip() for x in line.strip("|").split("|")]
            if len(c) == 8:
                cur["rows"].append(dict(zip(["model", "pr_auc", "roc_auc", "precision", "recall", "f1", "fpr", "p_at_10"],
                                            [c[0]] + [float(x) for x in c[1:]])))
    out["benchmark"] = [b for b in bm if b["rows"]]
    (P / "eda_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("eda_summary.json:", {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in out.items()})


if __name__ == "__main__":
    main()
