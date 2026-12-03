"""Full-population totals for the dashboard KPIs (the demo snapshot is a sample, so its own
counts would mislead — e.g. 48.5% red instead of the real share).

  python scripts/make_totals.py     -> data/processed/totals.json and data/demo/totals.json
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"


def main() -> None:
    s = pd.read_parquet(P / "lot_scores.parquet")
    deals = pd.read_parquet(P / "etender_deals.parquet", columns=["deal_id", "deal_status"])
    pre = s.merge(deals, on="deal_id", how="inner")
    pre = pre[pre.deal_status == "Баённома шакллантирилган"]
    red = s.risk_level == "qizil"
    totals = {
        "lots_total": int(len(s)),
        "red_total": int(red.sum()),
        "red_share": round(float(red.mean()), 4),
        "red_contract_amount": float(s.loc[red, "contract_amount"].sum()),
        "contract_amount_total": float(s.contract_amount.sum()),
        "pre_contract_total": int(len(pre)),
        "pre_contract_red": int((pre.risk_level == "qizil").sum()),
        "protocols_total": int(len(pd.read_parquet(P / "protocol_lots.parquet"))),
        "date_from": str(pd.to_datetime(s.protocol_date).min().date()),
        "date_to": str(pd.to_datetime(s.protocol_date).max().date()),
        "model": (f"model {s.model_version.iloc[0]} (ml/engine_v2.py): O'zbekiston signallari, faqat oldingi ma'lumot, "
                  "og'irliklar ma'lumotdan; 100 ballik indikator tizimi; qizil = boshlang'ich narx ≥ 500 mln so'm + kamida 2 indikator + kunlik sig'im (10×8)")
                 if "model_version" in s and s.model_version.iloc[0] == "v2"
                 else "vaqtinchalik baseline (ml/engine.py, percentile kalibrlash: qizil ~ eng yuqori 3%)",
    }
    for d in (P, ROOT / "data" / "demo"):
        (d / "totals.json").write_text(json.dumps(totals, ensure_ascii=False, indent=1), encoding="utf-8")
    print(totals)


if __name__ == "__main__":
    main()
