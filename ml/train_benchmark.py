"""Train/test benchmark on REAL labelled cartel data, then apply to Uzbek data.

  python -m ml.train_benchmark

Datasets (data/external/, see docs/sources.md):
  * Imhof & Wallimann — bid-screen features of firm coalitions, label `cartelperiod`
    (Japan / Switzerland / Italy).
  * GTI (Fazekas et al.) — contract-level features, label `is_cartel` (7 EU countries).

For each dataset two feature sets are evaluated:
  * FULL       — all numeric features (best achievable in that data)
  * TRANSFER   — only features we can also compute from Uzbek data (used for the Uzbek scores)

Splits (no leakage):
  * grouped 5-fold CV — groups = coalition id (Imhof) / cartel market id (GTI)
  * leave-one-country-out — train on the other countries, test on the held-out one
    (shows how well a model trained abroad works in a NEW market — the honest number for Uzbekistan)

Models: LogisticRegression, RandomForest, LightGBM, XGBoost, CatBoost
Baselines: single-screen rule, IsolationForest (unsupervised).
Metrics: PR-AUC, ROC-AUC, precision / recall / F1 / FPR at a threshold chosen on the TRAIN folds
(max F1), precision@top-10%.
Outputs: docs/benchmark.md, data/processed/uz_bid_screen_scores.parquet, data/processed/uz_lot_model_scores.parquet
"""
from __future__ import annotations

import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "external"
P = ROOT / "data" / "processed"
SEED = 42
md: list[str] = []


def emit(s: str = "") -> None:
    print(s)
    md.append(s)


# ---------------------------------------------------------------- models
def signed_log(x):
    return np.sign(x) * np.log1p(np.abs(x))


def make_models() -> dict:
    from catboost import CatBoostClassifier
    from lightgbm import LGBMClassifier
    from xgboost import XGBClassifier
    return {
        "LogisticRegression": make_pipeline(FunctionTransformer(signed_log), StandardScaler(),
                                            LogisticRegression(max_iter=2000, class_weight="balanced")),
        "RandomForest": RandomForestClassifier(n_estimators=300, min_samples_leaf=3, class_weight="balanced_subsample",
                                               n_jobs=-1, random_state=SEED),
        "LightGBM": LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, subsample=0.8,
                                   colsample_bytree=0.8, random_state=SEED, verbose=-1),
        "XGBoost": XGBClassifier(n_estimators=300, learning_rate=0.05, max_depth=5, subsample=0.8,
                                 colsample_bytree=0.8, random_state=SEED, n_jobs=-1, eval_metric="logloss"),
        "CatBoost": CatBoostClassifier(iterations=300, learning_rate=0.05, depth=6, random_seed=SEED, verbose=False),
    }


# ---------------------------------------------------------------- metrics
def threshold_max_f1(y, p) -> float:
    prec, rec, thr = precision_recall_curve(y, p)
    f1 = 2 * prec * rec / np.clip(prec + rec, 1e-9, None)
    return float(thr[np.nanargmax(f1[:-1])]) if len(thr) else 0.5


def metrics(y, p, thr) -> dict:
    yhat = (p >= thr).astype(int)
    tp = ((yhat == 1) & (y == 1)).sum(); fp = ((yhat == 1) & (y == 0)).sum()
    fn = ((yhat == 0) & (y == 1)).sum(); tn = ((yhat == 0) & (y == 0)).sum()
    k = max(1, int(round(0.10 * len(y))))
    top = np.argsort(-p)[:k]
    return {
        "pr_auc": average_precision_score(y, p) if y.sum() else np.nan,
        "roc_auc": roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": f1_score(y, yhat, zero_division=0),
        "fpr": fp / (fp + tn) if fp + tn else 0.0,
        "p_at_10": y[top].mean(),
        "base_rate": y.mean(),
    }


def evaluate(X: pd.DataFrame, y: np.ndarray, splits, rule_col: str, rule_low_is_cartel: bool) -> pd.DataFrame:
    rows = []
    for name, model in make_models().items():
        t0 = time.time()
        for fold, (tr, te) in enumerate(splits):
            m = model
            m.fit(X.iloc[tr], y[tr])
            p_tr = m.predict_proba(X.iloc[tr])[:, 1]
            p_te = m.predict_proba(X.iloc[te])[:, 1]
            r = metrics(y[te], p_te, threshold_max_f1(y[tr], p_tr))
            rows.append({"model": name, "fold": fold, **r})
        rows[-1]["secs"] = time.time() - t0
    # baselines on the same splits
    for fold, (tr, te) in enumerate(splits):
        s = -X[rule_col].to_numpy() if rule_low_is_cartel else X[rule_col].to_numpy()
        r = metrics(y[te], s[te], threshold_max_f1(y[tr], s[tr]))
        rows.append({"model": f"Rule: {rule_col}", "fold": fold, **r})
        iso = IsolationForest(n_estimators=200, random_state=SEED).fit(X.iloc[tr])
        a_tr, a_te = -iso.score_samples(X.iloc[tr]), -iso.score_samples(X.iloc[te])
        r = metrics(y[te], a_te, threshold_max_f1(y[tr], a_tr))
        rows.append({"model": "IsolationForest", "fold": fold, **r})
    return pd.DataFrame(rows)


def table(res: pd.DataFrame, title: str) -> pd.DataFrame:
    agg = res.groupby("model")[["pr_auc", "roc_auc", "precision", "recall", "f1", "fpr", "p_at_10", "base_rate"]].mean()
    agg = agg.sort_values("pr_auc", ascending=False)
    emit(f"**{title}**")
    emit("")
    emit("| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |")
    emit("|---|---|---|---|---|---|---|---|")
    for m, r in agg.iterrows():
        emit(f"| {m} | {r.pr_auc:.3f} | {r.roc_auc:.3f} | {r.precision:.3f} | {r.recall:.3f} | {r.f1:.3f} | {r.fpr:.3f} | {r.p_at_10:.3f} |")
    emit(f"\nKartel ulushi (test bo'laklari o'rtachasi): {agg.base_rate.iloc[0]:.1%} — PR-AUC shu darajadan yuqori bo'lsa, "
         f"model tasodifiydan yaxshi. Bo'laklar soni: {res.fold.nunique()}.\n")
    return agg


def run_block(name: str, d: pd.DataFrame, label: str, group: str, country: str, feats: list[str],
              rule_col: str, rule_low: bool) -> dict:
    X = d[feats].astype(float).fillna(d[feats].median(numeric_only=True))
    y = d[label].astype(int).to_numpy()
    out = {}
    # StratifiedGroupKFold: groups never split across train/test AND every fold keeps both classes
    # (plain GroupKFold put one 18,777-row all-negative Italian coalition into a single fold).
    gkf = list(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(X, y, d[group]))
    gkf = [(tr, te) for tr, te in gkf if 0 < y[te].sum() < len(te)]
    out["grouped"] = table(evaluate(X, y, gkf, rule_col, rule_low), f"{name} — guruhlangan 5-fold CV")
    countries = sorted(d[country].unique())
    loco = [(np.where(d[country] != c)[0], np.where(d[country] == c)[0]) for c in countries
            if d.loc[d[country] == c, label].nunique() == 2]
    out["loco"] = table(evaluate(X, y, loco, rule_col, rule_low), f"{name} — boshqa davlatda test (leave-one-country-out, {len(loco)} davlat)")
    return out


# ---------------------------------------------------------------- data
def load_imhof() -> pd.DataFrame:
    fr = [pd.read_csv(EXT / "imhof_wallimann" / f, sep=None, engine="python")
          for f in ("Japanesedata.csv", "Swissdata.csv", "Italiandata.csv")]
    d = pd.concat(fr, ignore_index=True).dropna(subset=["cartelperiod"])
    d["group"] = d.Country.astype(str) + "_" + d.idfirm_.astype(str)
    return d


def uz_bid_screens() -> pd.DataFrame:
    """Per protocol lot: CV (%), spread (ratio), % difference between the two lowest bids."""
    b = pd.read_parquet(P / "protocol_bids.parquet")
    b = b[b.qualified.fillna(False) & b.price_total.notna() & (b.price_total > 0)]
    rows = []
    for tid, g in b.groupby("trade_id"):
        x = np.sort(g.price_total.to_numpy(float))
        if len(x) < 2:
            continue
        rows.append({"trade_id": tid, "n_bids": len(x),
                     "mean3cvbid": x.std(ddof=1) / x.mean() * 100,
                     "mean3Spread": (x[-1] - x[0]) / x[0],
                     "mean3Diffperc": (x[1] - x[0]) / x[0] * 100})
    return pd.DataFrame(rows)


def uz_lot_features() -> pd.DataFrame:
    s = pd.read_parquet(P / "lot_scores.parquet")
    deals = pd.read_parquet(P / "etender_deals.parquet")[["deal_id", "winner_stir", "protocol_date"]]
    s = s.merge(deals[["deal_id"]], on="deal_id", how="left")
    s["year"] = pd.to_datetime(s.protocol_date).dt.year
    s["contract_count_bidder_yearly"] = s.groupby(["winner_stir", "year"]).deal_id.transform("size")
    return pd.DataFrame({
        "trade_id": s.trade_id, "deal_id": s.deal_id,
        "lot_bidscount": s.n_participants,
        "singleb_avg": s.cust_prior_single_rate,
        "relative_value": (1 - s.price_drop).clip(0.5, 1.3),
        "contract_count_bidder_yearly": s.contract_count_bidder_yearly,
    })


def fit_full_and_score(d, label, feats, model_name, uz: pd.DataFrame) -> np.ndarray:
    m = make_models()[model_name]
    X = d[feats].astype(float).fillna(d[feats].median(numeric_only=True))
    m.fit(X, d[label].astype(int))
    return m.predict_proba(uz[feats].astype(float).fillna(X.median()))[:, 1]


def main() -> None:
    emit("# Benchmark — real labelli kartel ma'lumotlarida train/test")
    emit("")
    emit("Avtomatik yaratilgan: `python -m ml.train_benchmark`. Seed 42. Labellar — sud/raqobat organi tasdiqlagan kartellar "
         "(Imhof & Wallimann; GTI / Fazekas va boshq.). O'zbekiston uchun real label yo'q: bu yerdagi metrikalar chet el "
         "ma'lumotida o'lchangan va O'zbekistonga avtomatik o'tmaydi.")
    emit("")

    # ---------------- Imhof & Wallimann
    iw = load_imhof()
    full_iw = [c for c in iw.select_dtypes("number").columns if c not in ("cartelperiod", "idfirm_")]
    tr_iw = ["mean3cvbid", "mean3Spread", "mean3Diffperc"]
    emit("## 1. Taklif darajasidagi screenlar — Imhof & Wallimann (Yaponiya, Shveytsariya, Italiya)")
    emit(f"Qatorlar: {len(iw):,}; kartel ulushi {iw.cartelperiod.mean():.1%}. Birlik — 3 firmali koalitsiya bir necha tenderda.")
    emit("")
    emit("### 1a. FULL — barcha {} feature".format(len(full_iw)))
    r_iw_full = run_block("Imhof FULL", iw, "cartelperiod", "group", "Country", full_iw, "mean3cvbid", True)
    emit("### 1b. TRANSFER — faqat O'zbekiston bayonnomalaridan hisoblanadigan 3 feature (CV, spread, 1-2 o'rin farqi)")
    r_iw_tr = run_block("Imhof TRANSFER", iw, "cartelperiod", "group", "Country", tr_iw, "mean3cvbid", True)

    # ---------------- GTI
    g = pd.read_csv(EXT / "gti_cartels" / "GTI_labelled_cartel_data_NOV2023.csv")
    full_g = [c for c in g.select_dtypes("number").columns if c not in ("is_cartel", "tender_year", "persistent_id")]
    tr_g = ["lot_bidscount", "singleb_avg", "relative_value", "contract_count_bidder_yearly"]
    emit("## 2. Lot darajasi — GTI (7 Yevropa davlati, 73 kartel ishi)")
    emit(f"Qatorlar: {len(g):,}; kartel ulushi {g.is_cartel.mean():.1%}. Guruh — kartel bozori (`cartel_id`).")
    emit("")
    emit("### 2a. FULL — barcha {} feature".format(len(full_g)))
    r_g_full = run_block("GTI FULL", g, "is_cartel", "cartel_id", "country", full_g, "lot_bidscount", True)
    emit("### 2b. TRANSFER — O'zbekiston etender ma'lumotidan hisoblanadigan 4 feature")
    r_g_tr = run_block("GTI TRANSFER", g, "is_cartel", "cartel_id", "country", tr_g, "lot_bidscount", True)

    # ---------------- choose by leave-one-country-out PR-AUC (new-market performance), apply to UZ
    def best(res):
        loco = res["loco"]
        ml = loco[~loco.index.str.startswith(("Rule", "IsolationForest"))]
        top = ml.pr_auc.idxmax()
        rules = loco[loco.index.str.startswith("Rule")]
        if len(rules) and rules.pr_auc.max() > ml.pr_auc.max():
            emit(f"- Diqqat: boshqa davlatda testda oddiy qoida ({rules.pr_auc.idxmax()}, PR-AUC {rules.pr_auc.max():.3f}) "
                 f"eng yaxshi ML modelidan ({top}, {ml.pr_auc.max():.3f}) yuqori. Ya'ni yangi bozorda oddiy screen ishonchliroq.")
        return top

    best_iw, best_g = best(r_iw_tr), best(r_g_tr)
    emit("## 3. Tanlangan modellar va O'zbekiston ma'lumotiga qo'llash")
    emit(f"Tanlash qoidasi: TRANSFER feature'lar bilan **boshqa davlatda test** PR-AUC eng yuqori model "
         f"(yangi bozorda ishlash — O'zbekiston uchun eng halol ko'rsatkich).")
    emit(f"- Taklif screen modeli: **{best_iw}** (LOCO PR-AUC {r_iw_tr['loco'].loc[best_iw,'pr_auc']:.3f})")
    emit(f"- Lot modeli: **{best_g}** (LOCO PR-AUC {r_g_tr['loco'].loc[best_g,'pr_auc']:.3f})")

    uzb = uz_bid_screens()
    uzb["cartel_screen_prob"] = fit_full_and_score(iw, "cartelperiod", tr_iw, best_iw, uzb)
    uzb.to_parquet(P / "uz_bid_screen_scores.parquet", index=False)
    tg = pd.read_csv(ROOT / "data" / "raw" / "etender" / "protocols" / "_targets.csv").set_index("trade_id").group
    uzb["group"] = uzb.trade_id.map(tg).fillna("other")
    emit("")
    emit(f"O'zbekiston bayonnomalari (≥2 malakali taklif): {len(uzb)} lot. Model ehtimoli guruhlar bo'yicha (mediana):")
    emit("")
    emit("| Guruh | Lotlar | Ehtimol mediana | Ehtimol ≥ 0.5 ulushi |")
    emit("|---|---|---|---|")
    for gname, gg in uzb.groupby("group"):
        emit(f"| {gname} | {len(gg)} | {gg.cartel_screen_prob.median():.3f} | {(gg.cartel_screen_prob >= 0.5).mean():.1%} |")

    uzl = uz_lot_features()
    uzl["cartel_lot_prob"] = fit_full_and_score(g, "is_cartel", tr_g, best_g, uzl)
    uzl.to_parquet(P / "uz_lot_model_scores.parquet", index=False)
    emit("")
    emit(f"O'zbekiston etender lotlari: {len(uzl):,}. Lot modeli ehtimoli: mediana {uzl.cartel_lot_prob.median():.3f}, "
         f"≥0.5 ulushi {(uzl.cartel_lot_prob >= 0.5).mean():.1%}.")
    emit("")
    emit("## 4. Xulosa va cheklovlar")
    emit("- FULL va TRANSFER farqi O'zbekiston ma'lumotida qaysi ma'lumot yetishmasligini ko'rsatadi.")
    emit("- Boshqa davlatda test natijasi guruhlangan CV'dan past bo'lsa, bu modelni yangi bozorga ko'chirish qiyinligini bildiradi "
         "(Huber & Imhof ham shuni qayd etgan). Shuning uchun O'zbekiston ballari **xavf ko'rsatkichi** sifatida ishlatiladi, "
         "aniqlik da'vosi qilinmaydi.")
    emit("- Yakuniy qizil/yashil chegarasi jamoa bilan precision–recall asosida kelishiladi. O'zbekiston bo'yicha real "
         "validatsiya uchun qo'mitaning tasdiqlangan ishlari kerak (pilot bosqich).")
    (ROOT / "docs" / "benchmark.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
