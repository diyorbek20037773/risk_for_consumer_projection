"""SYNTHETIC SCENARIO — "after integration" (user request, 2026-12-02).

  python -m ml.synthetic_integration

What it simulates: VM-653 item 4 says agency systems (tax, customs, registry of founders/relatives, e-signature,
UZEX submission IPs) are integrated within 3 months. We do NOT have that data. This module attaches a SYNTHETIC
closed-data layer to the REAL lots (real customers, real winners, real participant counts, real indicator scores),
injects affiliation/collusion groups at the rate reported by the Competition Committee for 2025, and measures how
well detection would work if such data existed.

Everything produced here is labelled SINTETIK. It is a what-if scenario, not a measured accuracy on real cases:
the numbers depend on the generation assumptions listed in PARAMS (stated openly in docs/synthetic_integration.md).
Real firm identities are never used in the synthetic layer: firms are pseudonymised (SF-xxxxxx).

Outputs: data/processed/synthetic_integration.json (+ copy in data/demo), docs/synthetic_integration.md
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"

# Base rates from the Committee's 2025 results (docs/sources.md #1): of >23,000 procurements checked,
# 685 had affiliation between participants and 61 between customer and participant.
RATE_A = 685 / 23000   # supplier-supplier affiliation / collusion share of lots
RATE_B = 61 / 23000    # customer-supplier affiliation share of lots

# How visible a hidden group is in each integrated source (probability that the link exists for a group member).
# These are ASSUMPTIONS, shown in the report; they were not tuned to reach any target metric.
LEVELS = {
    "oson":  {"founder": 0.8, "relative": 0.3, "ip": 0.7, "esign": 0.4, "phone": 0.5, "einvoice": 0.6, "customs": 0.3,
              "official": 0.8, "missing": 0.0},
    "o'rta": {"founder": 0.25, "relative": 0.5, "ip": 0.3, "esign": 0.1, "phone": 0.3, "einvoice": 0.5, "customs": 0.2,
              "official": 0.5, "missing": 0.1},
    "qiyin": {"founder": 0.05, "relative": 0.25, "ip": 0.1, "esign": 0.02, "phone": 0.1, "einvoice": 0.3, "customs": 0.1,
              "official": 0.25, "missing": 0.25},
}
# Innocent noise (legitimate reasons for shared data): accountant/service bureaus sharing IP+address, shared phones,
# chance family ties, ordinary trade between suppliers, common customs brokers.
NOISE = {"bureau_share": 0.04, "phone_share": 0.01, "family_collision": 0.02, "trade_partners": 3,
         "importer_share": 0.3, "n_brokers": 200}
LINKS = ["same_founder", "relative_founders", "same_ip", "same_esign", "same_phone", "einvoice_link", "customs_link",
         "official_relative"]
LINK_UZ = {"same_founder": "Umumiy ta'sischi (registr)", "relative_founders": "Ta'sischilar qarindosh (FHDY)",
           "same_ip": "Takliflar bir IP manzildan (UZEX)", "same_esign": "Bir ERI egasi imzolagan (UZEX)",
           "same_phone": "Umumiy telefon (soliq/registr)", "einvoice_link": "O'zaro e-faktura savdosi (soliq)",
           "customs_link": "Umumiy bojxona brokeri (bojxona)", "official_relative": "Buyurtmachi mas'uli g'olib ta'sischisining qarindoshi"}
SEEDS = (42, 7, 2026)
MINIMAL = ["same_founder", "same_ip", "same_esign", "same_phone", "einvoice_link"]


def sf(x: str) -> str:
    return "SF-" + hashlib.sha1(str(x).encode()).hexdigest()[:6]


def simulate(lots: pd.DataFrame, level: dict, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    firms = pd.Index(lots.winner_stir.astype(str).unique())
    nf = len(firms)
    fid = {f: i for i, f in enumerate(firms)}
    L = lots.reset_index(drop=True)
    win = L.winner_stir.astype(str).map(fid).to_numpy()
    n = L.n_participants.clip(1, 8).to_numpy()
    cust = L.customer_stir.astype(str).to_numpy()

    # bidder sets: real winner + (n-1) losers, 60% drawn from firms that won at the same customer
    by_cust = pd.Series(win).groupby(cust).apply(lambda x: np.unique(x.to_numpy())).to_dict()
    bidders = []
    for i in range(len(L)):
        b = [win[i]]
        pool = by_cust.get(cust[i], np.array([]))
        while len(b) < n[i]:
            c = rng.choice(pool) if len(pool) > 1 and rng.random() < 0.6 else rng.integers(nf)
            if c not in b:
                b.append(int(c))
        bidders.append(b)

    # --- synthetic closed-data registry (innocent baseline)
    founder = np.arange(nf)                       # person ids
    family = founder.copy()
    coll = rng.random(nf) < NOISE["family_collision"]
    family[coll] = rng.integers(0, max(nf // 50, 1), coll.sum()) + nf
    esign = founder.copy()
    ip = np.arange(nf)
    bureau = rng.random(nf) < NOISE["bureau_share"]
    ip[bureau] = rng.integers(0, max(bureau.sum() // 10, 1), bureau.sum()) + nf
    phone = np.arange(nf)
    ps = rng.random(nf) < NOISE["phone_share"]
    phone[ps] = rng.integers(0, max(ps.sum() // 5, 1), ps.sum()) + nf
    broker = np.where(rng.random(nf) < NOISE["importer_share"], rng.integers(0, NOISE["n_brokers"], nf), -1 - np.arange(nf))
    trade = {i: set(rng.integers(0, nf, NOISE["trade_partners"]).tolist()) for i in range(nf)}
    founder2 = np.full(nf, -1)                    # optional second founder

    y = np.zeros(len(L), dtype=int)
    kind = np.array([""] * len(L), dtype=object)

    # --- inject supplier-supplier groups until RATE_A of lots
    eligible = np.where(n >= 2)[0]
    lots_by_cust = pd.Series(eligible).groupby(cust[eligible]).apply(list).to_dict()
    custs = list(lots_by_cust)
    target_a = int(RATE_A * len(L))
    gid = 0
    while (y == 1).sum() < target_a:
        k = int(rng.integers(2, 6))
        members = rng.choice(nf, k, replace=False)
        cs = rng.choice(custs, int(rng.integers(1, 4)), replace=False)
        cand = [i for c in cs for i in lots_by_cust[c] if y[i] == 0]
        if len(cand) < 3:
            continue
        m = min(len(cand), int(rng.integers(5, 40)))
        chosen = rng.choice(cand, m, replace=False)
        for j, i in enumerate(chosen):
            w = members[j % k]                    # rotation of the winner
            others = [x for x in members if x != w][: max(n[i] - 1, 1)]
            b = [int(w)] + [int(x) for x in others]
            while len(b) < n[i]:
                c = int(rng.integers(nf))
                if c not in b:
                    b.append(c)
            bidders[i] = b
            y[i], kind[i] = 1, "A"
        # links between members, by visibility level (group-level draw, then per member 90%)
        lead = members[0]
        for key in ("founder", "relative", "ip", "esign", "phone", "einvoice", "customs"):
            if rng.random() >= level[key]:
                continue
            for x in members[1:]:
                if rng.random() > 0.9:
                    continue
                if key == "founder":
                    founder2[x] = founder[lead]
                elif key == "relative":
                    family[x] = family[lead]
                elif key == "ip":
                    ip[x] = ip[lead]
                elif key == "esign":
                    esign[x] = esign[lead]
                elif key == "phone":
                    phone[x] = phone[lead]
                elif key == "einvoice":
                    trade[x].add(int(lead)); trade[int(lead)].add(int(x))
                elif key == "customs":
                    broker[x] = broker[lead] if broker[lead] >= 0 else int(rng.integers(0, NOISE["n_brokers"]))
                    broker[lead] = broker[x]
        gid += 1

    # --- inject customer-supplier affiliation until RATE_B of lots
    official_family = {c: -10 - h for h, c in enumerate(np.unique(cust))}     # innocent: unique families
    for c in rng.choice(np.unique(cust), max(len(official_family) // 200, 1), replace=False):
        official_family[c] = family[int(rng.integers(nf))]                    # chance ties (noise)
    target_b = int(RATE_B * len(L))
    nb = 0
    order = rng.permutation(len(L))
    for i in order:
        if nb >= target_b:
            break
        if y[i] == 1:
            continue
        c, w = cust[i], win[i]
        idx = np.where((cust == c) & (win == w) & (y == 0))[0]
        if len(idx) < 2:
            continue
        y[idx], kind[idx] = 1, "B"
        nb += len(idx)
        if rng.random() < level["official"]:
            official_family[c] = family[w]

    # missing records (integration gaps)
    miss = rng.random(nf) < level["missing"]

    # --- lot-level link features
    feats = {k: np.zeros(len(L), dtype=int) for k in LINKS}
    for i, b in enumerate(bidders):
        for a_i in range(len(b)):
            for b_i in range(a_i + 1, len(b)):
                a, c = b[a_i], b[b_i]
                fa, fc = {founder[a], founder2[a]} - {-1}, {founder[c], founder2[c]} - {-1}
                if fa & fc:
                    feats["same_founder"][i] = 1
                if family[a] == family[c]:
                    feats["relative_founders"][i] = 1
                if not (miss[a] or miss[c]):
                    if ip[a] == ip[c]:
                        feats["same_ip"][i] = 1
                    if phone[a] == phone[c]:
                        feats["same_phone"][i] = 1
                    if c in trade[a] or a in trade[c]:
                        feats["einvoice_link"][i] = 1
                if esign[a] == esign[c]:
                    feats["same_esign"][i] = 1
                if broker[a] >= 0 and broker[a] == broker[c]:
                    feats["customs_link"][i] = 1
        if official_family[cust[i]] == family[win[i]]:
            feats["official_relative"][i] = 1
    out = pd.DataFrame(feats)
    out["y"], out["kind"] = y, kind
    out["risk_score"], out["n_indicators"] = L.risk_score.to_numpy(), L.n_indicators.to_numpy()
    out["customer"] = cust
    out["n_groups_a"] = gid
    return out


def top_k(y, s, k):
    idx = np.argsort(-s, kind="stable")[:k]
    tp = y[idx].sum()
    return tp / k, tp / max(y.sum(), 1)


def evaluate(d: pd.DataFrame, k_share: float) -> dict:
    y = d.y.to_numpy()
    k = int(k_share * len(d))
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=0)
    res = {}
    sets = {"faqat_ochiq_data": ["risk_score", "n_indicators"],
            "integratsiya_bilan": ["risk_score", "n_indicators"] + LINKS,
            # minimal set (joint review 2026-12-03): UZEX logs, registry history, tax e-invoice graph + phone;
            # kinship (FHDY), customs and official ties are left to the portal / later stages
            "minimal_4": ["risk_score", "n_indicators"] + MINIMAL}
    for name, cols in sets.items():
        X = d[cols].to_numpy(float)
        oof = np.zeros(len(d))
        for tr, te in cv.split(X, y, d.customer):
            m = LogisticRegression(max_iter=2000, class_weight="balanced").fit(X[tr], y[tr])
            oof[te] = m.predict_proba(X[te])[:, 1]
        prec, rec = top_k(y, oof, k)
        res[name] = {"pr_auc": average_precision_score(y, oof), "roc_auc": roc_auc_score(y, oof),
                     "precision_at_k": prec, "recall_at_k": rec}
        if name == "integratsiya_bilan":
            full = LogisticRegression(max_iter=2000, class_weight="balanced").fit(X, y)
            res["coef"] = dict(zip(cols, full.coef_[0].round(3).tolist()))
    # recall by type at k (integrated model)
    return res


def main() -> None:
    lots = pd.read_parquet(P / "lot_scores.parquet").drop_duplicates("trade_id", keep="last")
    k_share = float((lots.risk_level == "qizil").mean())
    report = {"generated_by": "python -m ml.synthetic_integration", "label": "SINTETIK SSENARIY — real aniqlik emas",
              "n_lots": len(lots), "rate_a": RATE_A, "rate_b": RATE_B, "k_share": k_share,
              "levels": LEVELS, "noise": NOISE, "seeds": list(SEEDS), "results": {}}
    for lvl, par in LEVELS.items():
        runs = []
        for sd in SEEDS:
            d = simulate(lots, par, sd)
            r = evaluate(d, k_share)
            r["base_rate"] = float(d.y.mean())
            r["link_rates_pos"] = {k: float(d.loc[d.y == 1, k].mean()) for k in LINKS}
            r["link_rates_neg"] = {k: float(d.loc[d.y == 0, k].mean()) for k in LINKS}
            runs.append(r)
            print(lvl, sd, {m: round(r[m]["pr_auc"], 3) for m in ("faqat_ochiq_data", "minimal_4", "integratsiya_bilan")})
        agg = {}
        for m in ("faqat_ochiq_data", "minimal_4", "integratsiya_bilan"):
            agg[m] = {met: {"mean": float(np.mean([r[m][met] for r in runs])), "min": float(np.min([r[m][met] for r in runs])),
                            "max": float(np.max([r[m][met] for r in runs]))} for met in runs[0][m]}
        agg["base_rate"] = float(np.mean([r["base_rate"] for r in runs]))
        agg["coef"] = runs[0]["coef"]
        agg["link_rates_pos"] = runs[0]["link_rates_pos"]
        agg["link_rates_neg"] = runs[0]["link_rates_neg"]
        report["results"][lvl] = agg
    for d in (P, ROOT / "data" / "demo"):
        (d / "synthetic_integration.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    write_doc(report)


def write_doc(r: dict) -> None:
    f = lambda x: f"{x:.2f}"
    md = ["# Sintetik ssenariy: integratsiyadan keyin (VM-653, 4-band)", "",
          "> **SINTETIK.** Bu real aniqlik emas. Yopiq ma'lumotlar (ta'sischilar, qarindoshlik, IP, ERI, soliq, bojxona) bizda yo'q; "
          "ular haqiqiy lotlar ustiga sun'iy qo'shilgan. Natija quyidagi taxminlarga bog'liq. Real aniqlik pilotda qo'mitaning "
          "tasdiqlangan ishlari bilan o'lchanadi.", "",
          "## Qanday qurilgan", "",
          f"- Asos: {r['n_lots']:,} ta HAQIQIY lot (buyurtmachi, g'olib, ishtirokchilar soni, joriy 100 ballik indikatorlar).",
          f"- Yashirin guruhlar ulushi qo'mitaning 2025-yilgi natijasidan: ishtirokchilar o'rtasida {r['rate_a']:.1%} (685 / 23 000), "
          f"buyurtmachi–ishtirokchi {r['rate_b']:.2%} (61 / 23 000) — `docs/sources.md` #1.",
          "- Firmalar taxallus bilan (SF-xxxxxx); real firma nomi sintetik qatlamda ishlatilmaydi.",
          "- Begunoh shovqin: buxgalteriya byurolari umumiy IP/manzil, umumiy telefon, tasodifiy qarindoshlik, oddiy savdo, umumiy brokerlar.",
          "- Model: logistik regressiya, 5 qatlamli StratifiedGroupKFold (buyurtmachi bo'yicha guruh), 3 ta seed.",
          f"- k = joriy qizil ulushi ({r['k_share']:.1%}) — navbat hajmi o'zgarmaydi.", "",
          "## Guruh yashirinish darajalari (taxmin, maqsadli raqamga moslanmagan)", "",
          "| Daraja | " + " | ".join(LEVELS["oson"]) + " |", "|---|" + "---|" * len(LEVELS["oson"])]
    for lvl, par in r["levels"].items():
        md.append(f"| {lvl} | " + " | ".join(f"{v:.2f}" for v in par.values()) + " |")
    md += ["", "## Natija", "", "| Daraja | Ma'lumot | PR-AUC | ROC-AUC | Precision@k | Recall@k |", "|---|---|---|---|---|---|"]
    for lvl, a in r["results"].items():
        for m, lab in (("faqat_ochiq_data", "faqat ochiq data (bugun)"), ("minimal_4", "minimal 4 integratsiya (sintetik)"),
                       ("integratsiya_bilan", "barcha integratsiyalar (sintetik)")):
            x = a[m]
            md.append(f"| {lvl} | {lab} | {f(x['pr_auc']['mean'])} [{f(x['pr_auc']['min'])}–{f(x['pr_auc']['max'])}] | "
                      f"{f(x['roc_auc']['mean'])} | {f(x['precision_at_k']['mean'])} | {f(x['recall_at_k']['mean'])} |")
        md.append(f"| {lvl} | tasodifiy daraja | {f(a['base_rate'])} | 0.50 | {f(a['base_rate'])} | {f(r['k_share'])} |")
    md += ["", "## Qaysi integratsiya eng ko'p foyda beradi ('o'rta' daraja, logistik koeffitsient)", "",
           "| Manba | Guruhlarda | Begunohlarda | Koeffitsient |", "|---|---|---|---|"]
    a = r["results"]["o'rta"]
    for k in LINKS:
        md.append(f"| {LINK_UZ[k]} | {a['link_rates_pos'][k]:.1%} | {a['link_rates_neg'][k]:.2%} | {a['coef'].get(k, 0):.2f} |")
    md += ["", "## Ma'nosi", "",
           "- Bugungi ochiq ma'lumot affillanganlikni deyarli ko'rmaydi (5 ta real ishda 0/5) — 'faqat ochiq data' qatori shuni ko'rsatadi.",
           "- Integratsiya bo'lsa, natija guruhlar qanchalik yaxshi yashiringaniga bog'liq: 'oson'dan 'qiyin'gacha oraliq — bitta raqam emas.",
           "- Shu sabab joriy etish rejasida ustuvorlik: yuqoridagi jadvalda eng katta koeffitsientli manbalar birinchi ulanadi."]
    (ROOT / "docs" / "synthetic_integration.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
