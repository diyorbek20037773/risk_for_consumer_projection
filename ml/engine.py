"""Risk risk engine v1 (etender completed deals, lot level).

  python -m ml.engine

risk = rules (interpretable red flags) + IsolationForest anomaly (unsupervised ML),
calibrated to 0–100 and mapped to a traffic light:
  binary output: red (qizil) >= 70, green (yashil) < 70.
  TEMPORARY BASELINE: the score is percentile-calibrated (70 ~ 97th percentile), so the red
  share (~3%) is a consequence of this calibration, not a finding. The real threshold comes
  from the selected model's test metrics (docs/model_plan.md).
Lots with score >= 40 get up to 3 Uzbek explanation sentences (rules + SHAP), so the
lot card can explain near-threshold green lots too; the UI shows only red / green.
Output: data/processed/lot_scores.parquet

The system produces RISK SIGNALS for human review, never accusations.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import IsolationForest

from ml.features import MODEL_FEATURES, build_features

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
SEED = 42
W_RULES, W_ANOMALY = 0.6, 0.4
RED = 70             # single decision threshold (binary output)
EXPLAIN_FROM = 40    # internal: generate explanations from this score up
CALIB = ([0.0, 0.85, 0.97, 1.0], [0.0, EXPLAIN_FROM, RED, 100.0])  # percentile -> score

# (key, condition, weight)
RULES = [
    ("low_comp_no_drop", lambda d: (d.n_participants <= 2) & (d.price_drop < 0.01), 25),
    ("captive_customer", lambda d: (d.cust_prior_lots >= 10) & (d.winner_share_at_customer >= 0.5), 25),
    ("winner_never_discounts", lambda d: (d.winner_prior_wins >= 5) & (d.winner_prior_lowdrop_rate >= 0.8), 20),
    ("single_bidder", lambda d: d.n_participants == 1, 15),
    ("repeat_pair", lambda d: d.pair_prior_wins >= 5, 15),
    ("drop_below_expected", lambda d: d.drop_vs_expected < d.drop_vs_expected.quantile(0.10), 10),
]

RULE_TEXT = {
    "low_comp_no_drop": lambda r: (f"Savdoda {'yagona' if r.n_participants == 1 else int(r.n_participants)}"
                                   f"{'' if r.n_participants == 1 else ' ta'} ishtirokchi qatnashgan va narx atigi {r.price_drop:.1%} ga tushgan."),
    "captive_customer": lambda r: f"G'olib shu buyurtmachining oldingi {int(r.cust_prior_lots)} ta savdosining {r.winner_share_at_customer:.0%} ini yutgan.",
    "winner_never_discounts": lambda r: f"G'olib oldingi {int(r.winner_prior_wins)} ta g'alabasining {r.winner_prior_lowdrop_rate:.0%} ida narxni deyarli tushirmagan.",
    "single_bidder": lambda r: "Savdoda yagona ishtirokchi qatnashgan.",
    "repeat_pair": lambda r: f"G'olib shu buyurtmachida bundan oldin {int(r.pair_prior_wins)} marta yutgan.",
    "drop_below_expected": lambda r: f"Narx pasayishi ({r.price_drop:.1%}) shu raqobat darajasi uchun odatdagidan ({r.expected_drop:.1%}) ancha past.",
}

FEATURE_UZ = {
    "price_drop": "narx pasayishi", "drop_vs_expected": "kutilgan narx pasayishidan farq",
    "n_participants": "ishtirokchilar soni", "log_start": "lot summasi", "is_budget": "buyurtmachi turi",
    "log_cust_prior_lots": "buyurtmachining savdolar soni",
    "cust_prior_single_rate": "buyurtmachida yagona ishtirokchili savdolar ulushi",
    "cust_prior_lowcomp_rate": "buyurtmachida kam raqobatli savdolar ulushi",
    "cust_prior_lowdrop_rate": "buyurtmachida narx tushmagan savdolar ulushi",
    "winner_share_at_customer": "g'olibning shu buyurtmachidagi ulushi",
    "log_pair_prior_wins": "g'olib–buyurtmachi takroriy g'alabalari",
    "log_winner_prior_wins": "g'olibning g'alabalari soni",
    "winner_prior_lowdrop_rate": "g'olib narxni tushirmagan g'alabalar ulushi",
    "log_winner_prior_customers": "g'olibning buyurtmachilari soni",
}
DISCLAIMER = "Bu ayblov emas, balki xavf signali: tekshiruvga tavsiya etiladi."


def score(d: pd.DataFrame) -> pd.DataFrame:
    total_w = sum(w for _, _, w in RULES)
    d["rule_raw"] = 0.0
    for key, cond, w in RULES:
        d["r_" + key] = cond(d).astype(int)
        d["rule_raw"] += d["r_" + key] * w / total_w

    X = d[MODEL_FEATURES].to_numpy(dtype=float)
    iso = IsolationForest(n_estimators=100, max_samples=2048, random_state=SEED, n_jobs=-1).fit(X)
    raw_anom = -iso.score_samples(X)                      # higher = more anomalous
    d["anomaly_pct"] = pd.Series(raw_anom).rank(pct=True).to_numpy()
    # Anomaly counts only on the risky side (price fell less than expected for this competition)
    d["anomaly_gated"] = d.anomaly_pct * (d.drop_vs_expected <= 0)

    combined = W_RULES * d.rule_raw + W_ANOMALY * d.anomaly_gated
    pct = combined.rank(pct=True, method="max")
    d["risk_score"] = np.interp(pct, *CALIB).round().astype(int)
    d["risk_level"] = np.where(d.risk_score >= RED, "qizil", "yashil")
    return d, iso


def explain(d: pd.DataFrame, iso: IsolationForest) -> pd.DataFrame:
    flagged = d.index[d.risk_score >= EXPLAIN_FROM]
    X = d.loc[flagged, MODEL_FEATURES].to_numpy(dtype=float)
    sv = shap.TreeExplainer(iso).shap_values(X)
    # TreeExplainer explains the path-length output: negative contribution = pushes towards anomaly.
    top_feat = np.array(MODEL_FEATURES)[np.argmin(sv, axis=1)]
    d["top_anomaly_feature"] = None
    d.loc[flagged, "top_anomaly_feature"] = top_feat

    reasons = []
    for idx, r in d.loc[flagged].iterrows():
        active = [k for k, _, _ in RULES if r["r_" + k]]
        if "low_comp_no_drop" in active and "single_bidder" in active:
            active.remove("single_bidder")  # already said in the low-competition sentence
        rs = [RULE_TEXT[k](r) for k in active]
        if r.anomaly_gated >= 0.9:
            rs.append(f"ML model (IsolationForest) bu savdoni umumiy naqshdan keskin farq qiladi deb baholadi; "
                      f"asosiy omil: {FEATURE_UZ[r.top_anomaly_feature]}.")
        reasons.append(" | ".join(rs[:3]) if rs else "Bir nechta kuchsiz signal birgalikda.")
    d["reasons"] = ""
    d.loc[flagged, "reasons"] = reasons
    return d


def main() -> None:
    deals = pd.read_parquet(P / "etender_deals.parquet")
    d = build_features(deals)
    d, iso = score(d)
    d = explain(d, iso)
    cols = ["deal_id", "trade_id", "lot_number", "protocol_date", "title", "customer_name", "customer_stir",
            "winner_name", "winner_stir", "start_amount", "contract_amount", "n_participants", "price_drop",
            "expected_drop", "rule_raw", "anomaly_pct", "anomaly_gated", "risk_score", "risk_level",
            "top_anomaly_feature", "reasons", "cust_prior_lots", "pair_prior_wins", "winner_prior_wins"
            ] + [c for c in d.columns if c.startswith("r_")] + MODEL_FEATURES
    cols = list(dict.fromkeys(cols))  # keep order, drop duplicates
    d[cols].to_parquet(P / "lot_scores.parquet", index=False)

    print(f"scored lots: {len(d):,}  ({d.protocol_date.min():%Y-%m-%d} .. {d.protocol_date.max():%Y-%m-%d})")
    lv = d.risk_level.value_counts()
    for k in ("qizil", "yashil"):
        sub = d[d.risk_level == k]
        print(f"  {k:7s} {len(sub):7,} ({len(sub)/len(d):5.1%})  contracts {sub.contract_amount.sum()/1e9:9,.0f} mlrd so'm")
    print("rule hit rates:", {k: f"{d['r_'+k].mean():.1%}" for k, _, _ in RULES})
    print("rule hit rates among red:", {k: f"{d.loc[d.risk_level=='qizil','r_'+k].mean():.0%}" for k, _, _ in RULES})
    print("top anomaly features among red:", d.loc[d.risk_level == "qizil", "top_anomaly_feature"].value_counts().head(5).to_dict())


if __name__ == "__main__":
    main()
