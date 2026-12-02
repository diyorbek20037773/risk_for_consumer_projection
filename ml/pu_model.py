"""PU learning (positive–unlabeled) on Uzbek protocol lots: "make the data talk".

  python -m ml.pu_model

Idea
  * P (positives) = lots whose firms/commission ALREADY showed collusion-type behaviour in EARLIER
    lots (history only): perennial runner-up, commission concentration, or >= 5 prior INN risk events.
  * U (unlabeled) = every other protocol lot. Unlabeled is NOT "clean" — that is why PU, not plain
    classification.
  * The model learns from CURRENT-lot observables only (prices, timing, bidders, qualification),
    so it can flag the same pattern for firms with NO history (new firms, renamed firms).
Method: Elkan & Noto (2008). A classifier g(x) = P(labeled | x) is trained with out-of-fold
predictions (StratifiedGroupKFold by customer, so one customer's batch never sits on both sides);
c = mean g on labeled positives; PU probability f(x) = min(1, g(x) / c).
Explanations: CatBoost SHAP -> top-3 features per lot -> plain Uzbek sentences + "what to check".
Outputs: data/processed/pu_scores.parquet, docs/pu_model.md
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, Pool
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
SEED = 42

FEATURES = {  # name: (Uzbek sentence when the feature pushes risk UP, what to check)
    "n_qualified": ("Malakadan o'tgan ishtirokchilar soni kam ({v:.0f}).", "Boshqa ishtirokchilar nima uchun qatnashmagani yoki chetlatilganini tekshiring."),
    "disq_share": ("Ishtirokchilarning {v:.0%} i malakadan o'tmagan.", "Chetlatish sabablari asosliligini va talablar bitta firmaga moslanmaganini tekshiring."),
    "loser_to_start": ("Yutqazgan taklif boshlang'ich narxning {v:.1%} iga teng.", "Yutqazgan firma haqiqatan yutishga harakat qilganmi — uning boshqa savdolardagi narxlarini solishtiring."),
    "winner_to_start": ("G'olib narxi boshlang'ich narxning {v:.1%} i.", "Bozor narxi bilan solishtiring (narx kam tushgan)."),
    "gap_1_2": ("1- va 2-o'rin narxlari farqi juda kichik ({v:.2%}).", "Ikki taklif hujjatlarini (muallif, shablon) solishtiring."),
    "cv": ("Takliflar narxi bir-biriga juda yaqin (tarqalish {v:.3f}).", "Takliflar mustaqil tayyorlanganmi — hujjat metama'lumotlarini so'rang."),
    "min_gap_min": ("Takliflar orasidagi eng qisqa vaqt {v:.0f} daqiqa.", "UZEX'dan takliflar yuborilgan IP manzil va ERI ma'lumotini so'rang."),
    "identical_tech": ("Ishtirokchilarning texnik ballari bir xil.", "Texnik hujjatlar bir manbadan tayyorlanmaganini tekshiring."),
    "identical_totals": ("Ikki taklifning jami narxi bir xil.", "Narxlar qanday hisoblanganini so'rang."),
    "tech_spread": ("Texnik ballar farqi ({v:.1f}) g'olibni hal qilgan.", "Ekspert baholashi asosliligini tekshiring."),
    "eval_ball": ("Baholash ball usulida (sub'ektiv texnik ball bor).", "Texnik mezonlar va ekspert izohlarini ko'rib chiqing."),
    "n_products": ("Lotdagi tovar qatorlari soni {v:.0f}.", "Tovarlar to'plami raqobatni cheklamaganini tekshiring."),
    "qual_fail": ("Malaka tekshiruvlaridan {v:.0f} ta o'tmagan holat.", "Soliq/MIB/reyestr bo'yicha rasmiy ma'lumotni tekshiring."),
    "n_participants": ("Savdoda {v:.0f} ta ishtirokchi.", "Ishtirokchilar sonini o'xshash savdolar bilan solishtiring."),
    "price_drop": ("Narx pasayishi {v:.1%}.", "Narx pasayishini o'xshash savdolar bilan solishtiring."),
    "log_start": ("Lot summasi katta.", "Summa xarid usuliga mosligini tekshiring."),
    "is_budget": ("Byudjet buyurtmachisi.", "—"),
    "submit_to_protocol_h": ("Oxirgi taklifdan bayonnomagacha {v:.0f} soat.", "Baholash muddati odatiyligini tekshiring."),
}


def build_features() -> pd.DataFrame:
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    lots = pd.read_parquet(P / "protocol_lots.parquet").set_index("trade_id")
    qual = pd.read_parquet(P / "protocol_qualification.parquet") if (P / "protocol_qualification.parquet").exists() else None
    prods = pd.read_parquet(P / "protocol_products.parquet") if (P / "protocol_products.parquet").exists() else None
    rows = []
    for tid, g in bids.groupby("trade_id"):
        q = g[g.qualified.fillna(False) & g.price_total.notna()].sort_values("price_total")
        st = lots.at[tid, "start_amount"] if tid in lots.index else np.nan
        pr = q.price_total.to_numpy(float)
        losers = q[~q.is_winner.fillna(False)]
        w = q[q.is_winner.fillna(False)]
        t = g.submitted_at.dropna().sort_values()
        ts = q.tech_score.dropna()
        rows.append({
            "trade_id": tid, "n_qualified": len(q), "disq_share": float((~g.qualified.fillna(False)).mean()),
            "loser_to_start": losers.price_total.min() / st if len(losers) and st else np.nan,
            "winner_to_start": w.price_total.iloc[0] / st if len(w) and st else np.nan,
            "gap_1_2": pr[1] / pr[0] - 1 if len(pr) >= 2 and pr[0] else np.nan,
            "cv": pr.std(ddof=1) / pr.mean() if len(pr) >= 2 else np.nan,
            "min_gap_min": t.diff().dt.total_seconds().div(60).min() if len(t) > 1 else np.nan,
            "identical_tech": int(len(ts) >= 2 and ts.nunique() < len(ts)),
            "identical_totals": int(len(pr) >= 2 and len(np.unique(np.round(pr))) < len(pr)),
            "tech_spread": ts.max() - ts.min() if len(ts) >= 2 else np.nan,
            "eval_ball": int(str(lots.at[tid, "eval_method"]).startswith("Ball")) if tid in lots.index else 0,
            "submit_to_protocol_h": ((pd.to_datetime(lots.at[tid, "protocol_datetime"]) - t.max()).total_seconds() / 3600
                                     if tid in lots.index and len(t) else np.nan),
        })
    f = pd.DataFrame(rows)
    if qual is not None:
        f["qual_fail"] = f.trade_id.map((~qual.passed.fillna(True)).groupby(qual.trade_id).sum()).fillna(0)
    if prods is not None:
        f["n_products"] = f.trade_id.map(prods.groupby("trade_id").size()).fillna(1)
    return f


def main() -> None:
    s = pd.read_parquet(P / "lot_scores.parquet")
    lot = s[s.has_protocol].sort_values("deal_id").drop_duplicates("trade_id", keep="last")
    lot = lot[["trade_id", "customer_stir", "n_participants", "price_drop", "log_start", "is_budget",
               "f_perennial_runner_up", "f_commission_concentration", "inn_prior_events"]]
    d = build_features().merge(lot, on="trade_id", how="inner")
    d["label"] = ((d.f_perennial_runner_up == 1) | (d.f_commission_concentration == 1) | (d.inn_prior_events >= 5)).astype(int)
    # Behaviour only: context features (lot size, customer type, number of products, evaluation speed) let the
    # model learn WHO (segment) instead of HOW (bidding behaviour) and give useless reasons -> excluded.
    CONTEXT = {"log_start", "is_budget", "n_products", "submit_to_protocol_h"}
    feats = [c for c in FEATURES if c in d.columns and c not in CONTEXT]
    X = d[feats].astype(float)
    y = d.label.to_numpy()
    groups = d.customer_stir.fillna("na").to_numpy()

    oof_cb, oof_lr = np.zeros(len(d)), np.zeros(len(d))
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    for tr, te in cv.split(X, y, groups):
        cb = CatBoostClassifier(iterations=400, depth=4, learning_rate=0.05, auto_class_weights="Balanced",
                                random_seed=SEED, verbose=False)
        cb.fit(X.iloc[tr], y[tr])
        oof_cb[te] = cb.predict_proba(X.iloc[te])[:, 1]
        lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
        lr.fit(X.iloc[tr].fillna(X.iloc[tr].median()), y[tr])
        oof_lr[te] = lr.predict_proba(X.iloc[te].fillna(X.iloc[tr].median()))[:, 1]

    m = {"CatBoost": (average_precision_score(y, oof_cb), roc_auc_score(y, oof_cb)),
         "LogisticRegression": (average_precision_score(y, oof_lr), roc_auc_score(y, oof_lr))}
    best = max(m, key=lambda k: m[k][0])
    g_oof = oof_cb if best == "CatBoost" else oof_lr
    c = float(g_oof[y == 1].mean())

    final = CatBoostClassifier(iterations=400, depth=4, learning_rate=0.05, auto_class_weights="Balanced",
                               random_seed=SEED, verbose=False).fit(X, y)
    shap = final.get_feature_importance(Pool(X, y), type="ShapValues")[:, :-1]
    # Out-of-fold, so a lot is never scored by a model that saw it. pu_score = g(x) is rank-equivalent to the
    # Elkan-Noto PU probability g/c but is NOT clipped (clipping g/c at 1 tied 27% of lots and broke the
    # "top 10%" ranking). Only ranks are shown in the UI ("who to check first", never "who is guilty").
    d["pu_score"] = g_oof
    d["pu_prob_uncalibrated"] = np.clip(g_oof / c, 0, 1)
    reasons, checks = [], []
    for i in range(len(d)):
        top = [j for j in np.argsort(-shap[i]) if shap[i, j] > 0][:3]
        rs, ck = [], []
        for j in top:
            name = feats[j]
            v = X.iat[i, j]
            if pd.isna(v):
                continue
            rs.append(FEATURES[name][0].format(v=v))
            if FEATURES[name][1] != "—":
                ck.append(FEATURES[name][1])
        reasons.append(" | ".join(rs))
        checks.append(" | ".join(dict.fromkeys(ck)))
    d["pu_reasons"], d["pu_checks"] = reasons, checks
    imp = pd.Series(np.abs(shap).mean(axis=0), index=feats).sort_values(ascending=False)
    d[["trade_id", "pu_score", "pu_prob_uncalibrated", "pu_reasons", "pu_checks", "label"]].to_parquet(P / "pu_scores.parquet", index=False)

    tg = pd.read_csv(ROOT / "data/raw/etender/protocols/_targets.csv").set_index("trade_id").group
    d["group"] = d.trade_id.map(tg).fillna("other")
    grp = d.groupby("group").agg(lots=("trade_id", "size"), mean_score=("pu_score", "mean"),
                                 share_ge_05=("pu_score", lambda x: (x >= 0.5).mean()))
    md = ["# PU learning — joriy lot naqshlari", "",
          "> **Asosiy ta'rif (jamoa qarori, 2026-12-02):** PU learning amaliyotda **\"kimni birinchi tekshirish kerak?\"** degan "
          "savolga javob beradi. **\"Kim aybdor?\"** degan savolga javob bermaydi. UI'da, PDF'da va pitch'da faqat tekshiruv "
          "navbatini tartiblash vositasi sifatida taqdim etiladi — ehtimol yoki ayblov emas. `pu_score` = g(x), faqat tartib uchun "
          "(kalibrlanmagan).", "",
          "Avtomatik: `python -m ml.pu_model`. Elkan & Noto (2008).", "",
          f"- Lotlar: {len(d):,}; P (tarixdan musbat): {int(y.sum())} ({y.mean():.1%}); U (noma'lum): {int((y == 0).sum())}.",
          f"- Model faqat JORIY lot belgilaridan o'rganadi ({len(feats)} ta): narxlar, vaqt, ishtirokchilar, malaka, baholash usuli.",
          "- Bo'linish: StratifiedGroupKFold (buyurtmachi bo'yicha) — bitta buyurtmachining partiyasi train va testga bo'linmaydi.", "",
          "| Model | PR-AUC (P vs U, out-of-fold) | ROC-AUC |", "|---|---|---|"]
    for k, (a, b) in m.items():
        md.append(f"| {k}{' (tanlandi)' if k == best else ''} | {a:.3f} | {b:.3f} |")
    md += ["", f"Tasodifiy daraja (P ulushi): {y.mean():.3f}. c = {c:.3f}. PR-AUC bu yerda P va U ni ajratish bo'yicha "
           "pastki chegara (U ichida ham kartel bo'lishi mumkin).", "", "## Eng muhim naqshlar (SHAP)", "",
           "| Feature | O'rtacha ta'sir |", "|---|---|"]
    md += [f"| {k} | {v:.3f} |" for k, v in imp.head(10).items()]
    md += ["", "## Guruhlar bo'yicha PU ball", "", "| Guruh | Lotlar | O'rtacha ball | Ball ≥ 0.5 |", "|---|---|---|---|"]
    md += [f"| {g} | {int(r.lots)} | {r.mean_score:.3f} | {r.share_ge_05:.1%} |" for g, r in grp.iterrows()]
    md += ["", "Cheklov: P tarixiy signallardan olingan (haqiqiy label emas). Real aniqlik qo'mitaning tasdiqlangan ishlari bilan pilotda o'lchanadi."]
    (ROOT / "docs" / "pu_model.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    ex = d.sort_values("pu_score", ascending=False).head(2)
    for r in ex.itertuples():
        print(f"\n[{r.pu_score:.2f}] {r.pu_reasons}\n  Tekshirish: {r.pu_checks}")


if __name__ == "__main__":
    main()
