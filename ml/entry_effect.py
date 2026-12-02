"""Competition effect on price and a potential-savings ESTIMATE for low-competition / red lots.

  python -m ml.entry_effect [--boot 200] [--seed 42]

Question: when more firms bid in the same market, how much more does the price drop? We use it to estimate
how much LESS the low-competition (and red) lots might have cost with 4+ bidders. This is an estimate of
potential savings, not proven damage; a red lot is a risk signal, never an accusation.

Data: etender_deals.parquet, UZS lots, one deal per trade (accepted/executed deal preferred over refused ones),
price_drop = (start - contract) / start, kept in [0, 0.95] (contract above start or > 95% drop = data errors).

Market definition (documented choice)
  * MAIN: market = customer STIR. Reason: the product group (icppa enktCodes) can be attached to etender lots
    exactly via lot_number == icppa lotId (customer STIR agrees in 99.8% of matches), but icppa only covers
    lots from Nov 2025, i.e. ~12% of etender UZS lots. Within one customer, lots are mostly the same kind of
    purchase, so customer FE removes most product/region differences.
  * ROBUSTNESS: market = customer STIR x product group (first two levels of the first enktCode, e.g. "66.30")
    on the icppa-linked subset, and customer-only FE on the same subset (separates sample vs definition).

Main estimate: OLS of price_drop on bidder-count dummies (n=1, n=3, n>=4; reference n=2) with market and
month fixed effects (two-way within transformation, singleton markets dropped). Marginal effect of +1 bidder:
linear n (capped at 10) on lots with n>=2, same FE. Robustness: + log(start_amount). 95% CIs by a cluster
bootstrap over markets (seed 42).

Event study (proxy): bidder identities of LOSING firms exist only in ~1,065 protocol lots, so "first lot
where a never-seen bidder appears" is not identifiable on etender deals. Proxy: in each customer, the first
time the same firm has won 3 lots in a row; treated = the next lot is won by a firm that never won at this
customer before (entry), control = the incumbent wins again. Outcome = mean price_drop of the 3 lots after
that lot minus the 3 streak lots before (event lot excluded); DiD = treated - control, cluster bootstrap.

Money: for red lots (lot_scores.parquet, risk_level == 'qizil'), red lots still before contract
(deal_status == 'Баённома шакллантирилган') and, for context, all low-competition lots (n<=2, drop<1%):
  (b, headline)  start x max(0, expected drop at 4+ bidders - actual drop), expected = market FE + month FE
                 + beta(4+)  [the literal formula]
  (a, conservative) start x max(0, beta(4+) - beta(n of the lot))  [competition effect only]
Ranges = 2.5-97.5% of the totals over the bootstrap draws of the coefficients.
Output: data/processed/entry_effect.json (+ entry_effect_cache.npz = main coefficient draws).
After every engine_v2 rerun: `python -m ml.entry_effect --savings-only` refreshes the money part (~1 min).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ml.inn_profile import norm as firm_key

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
PRECONTRACT = "Баённома шакллантирилган"
REFUSED = ("рад етилган", "бекор қилинган")


# ------------------------------------------------------------------ data
def load_lots() -> tuple[pd.DataFrame, dict]:
    d = pd.read_parquet(P / "etender_deals.parquet")
    info = {"etender_rows": int(len(d))}
    d = d[d.currency == "Сум"].copy()
    info["uzs_rows"] = int(len(d))
    d["refused"] = d.deal_status.fillna("").str.contains("|".join(REFUSED))
    d = d.sort_values(["trade_id", "refused", "deal_id"]).drop_duplicates("trade_id")
    info["uzs_trades"] = int(len(d))
    bad = ~d.price_drop.between(0, 0.95) | (d.start_amount <= 0) | d.customer_stir.isna()
    info["dropped_bad_price_drop"] = int(bad.sum())
    d = d[~bad].copy()
    d["month"] = d.protocol_date.dt.to_period("M").astype(str)
    d["n"] = d.n_participants.astype(int)
    d["ncat"] = np.select([d.n == 1, d.n == 2, d.n == 3], ["1", "2", "3"], "4+")
    # product group from icppa (exact lot-number link)
    ic = pd.read_parquet(P / "icppa_lots.parquet", columns=["lotId", "enktCodes", "organInn"])
    ic["lot_number"] = ic.lotId.astype(str)
    ic["pgroup"] = ic.enktCodes.fillna("").str.split("\n").str[0].str.extract(r"^(\d{2}\.\d{2})", expand=False)
    ic = ic.dropna(subset=["pgroup"]).drop_duplicates("lot_number")
    d = d.merge(ic[["lot_number", "pgroup", "organInn"]], on="lot_number", how="left")
    info["icppa_linked_trades"] = int(d.pgroup.notna().sum())
    info["icppa_link_customer_agree"] = float((d.organInn == d.customer_stir)[d.pgroup.notna()].mean())
    return d.drop(columns=["organInn"]), info


# ------------------------------------------------------------------ two-way FE OLS
def _codes(x) -> np.ndarray:
    return pd.factorize(pd.Series(x))[0]


def _demean(M: np.ndarray, gs: list[np.ndarray], tol: float = 1e-10, maxit: int = 500) -> np.ndarray:
    M = M.copy()
    cnts = [np.bincount(g) for g in gs]
    for _ in range(maxit):
        delta = 0.0
        for g, c in zip(gs, cnts):
            for j in range(M.shape[1]):
                mu = np.bincount(g, weights=M[:, j], minlength=len(c)) / c
                M[:, j] -= mu[g]
                delta = max(delta, float(np.abs(mu).max()))
        if delta < tol:
            break
    return M


def _drop_singletons(df: pd.DataFrame, mkt: str) -> pd.DataFrame:
    while True:
        s = df.groupby(mkt)[mkt].transform("size")
        if (s > 1).all():
            return df
        df = df[s > 1]


def twfe(y: np.ndarray, X: np.ndarray, g1: np.ndarray, g2: np.ndarray) -> np.ndarray:
    Z = _demean(np.column_stack([y, X]), [g1, g2])
    beta, *_ = np.linalg.lstsq(Z[:, 1:], Z[:, 0], rcond=None)
    return beta


def fe_components(r: np.ndarray, g1: np.ndarray, g2: np.ndarray, iters: int = 200) -> tuple[np.ndarray, np.ndarray]:
    """Decompose r ~ alpha[g1] + gamma[g2] (the sum is identified)."""
    c1, c2 = np.bincount(g1), np.bincount(g2)
    a, gm = np.zeros(len(c1)), np.zeros(len(c2))
    for _ in range(iters):
        a = np.bincount(g1, weights=r - gm[g2], minlength=len(c1)) / c1
        gm = np.bincount(g2, weights=r - a[g1], minlength=len(c2)) / c2
    return a, gm


def design(df: pd.DataFrame, kind: str, control: bool) -> tuple[np.ndarray, list[str]]:
    if kind == "dummies":
        cols = ["n1", "n3", "n4p"]
        X = np.column_stack([(df.n == 1), (df.n == 3), (df.n >= 4)]).astype(float)
    elif kind == "detail":
        cols = ["n1", "n3", "n4", "n5", "n6", "n7", "n8p"]
        X = np.column_stack([(df.n == 1), (df.n == 3), (df.n == 4), (df.n == 5), (df.n == 6), (df.n == 7),
                             (df.n >= 8)]).astype(float)
    else:  # linear
        cols = ["n_linear"]
        X = df.n.clip(upper=10).to_numpy(float)[:, None]
    if control:
        X = np.column_stack([X, np.log(df.start_amount.to_numpy(float))])
        cols = cols + ["log_start"]
    return X, cols


def fit_spec(df: pd.DataFrame, mkt: str, kind: str, control: bool, boot: int, seed: int) -> dict:
    df = df if kind != "linear" else df[df.n >= 2]
    df = _drop_singletons(df, mkt).reset_index(drop=True)
    y = df.price_drop.to_numpy(float)
    X, cols = design(df, kind, control)
    g1, g2 = _codes(df[mkt]), _codes(df.month)
    beta = twfe(y, X, g1, g2)
    draws = np.full((boot, len(cols)), np.nan)
    if boot:
        rng = np.random.default_rng(seed)
        rows_by = pd.Series(np.arange(len(df))).groupby(g1).apply(np.asarray).to_list()
        nm = len(rows_by)
        for b in range(boot):
            pick = rng.integers(nm, size=nm)
            idx = np.concatenate([rows_by[m] for m in pick])
            gb = np.repeat(np.arange(nm), [len(rows_by[m]) for m in pick])
            draws[b] = twfe(y[idx], X[idx], gb, _codes(g2[idx]))
    out = {"market": mkt, "kind": kind, "log_start_control": control, "n_lots": int(len(df)),
           "n_markets": int(g1.max() + 1), "coef": {}}
    for j, c in enumerate(cols):
        out["coef"][c] = {"est": float(beta[j])}
        if boot:
            out["coef"][c].update(lo95=float(np.nanquantile(draws[:, j], 0.025)),
                                  hi95=float(np.nanquantile(draws[:, j], 0.975)))
    out["_beta"], out["_draws"], out["_df"], out["_g"] = beta, draws, df, (g1, g2)
    return out


# ------------------------------------------------------------------ event study (proxy)
def event_study(d: pd.DataFrame, k: int, boot: int, seed: int) -> dict:
    d = d.sort_values(["customer_stir", "protocol_date", "trade_id"]).copy()
    d["wkey"] = d.winner_stir.where(d.winner_stir.notna() & (d.winner_stir.astype(str).str.len() > 0),
                                    firm_key(d.winner_name))
    rows = []
    for cust, g in d.groupby("customer_stir", sort=False):
        if len(g) < 2 * k + 1:
            continue
        w, drop, n = g.wkey.to_numpy(), g.price_drop.to_numpy(float), g.n.to_numpy(float)
        for t in range(k, len(g) - k):
            if len(set(w[t - k:t])) == 1:
                inc = w[t - 1]
                if w[t] == inc:
                    grp = "control"
                elif w[t] not in set(w[:t]):
                    grp = "entry"
                else:
                    break  # a previously seen non-incumbent: neither clean entry nor continuation
                rows.append({"cust": cust, "group": grp,
                             "d_drop": drop[t + 1:t + 1 + k].mean() - drop[t - k:t].mean(),
                             "d_n": n[t + 1:t + 1 + k].mean() - n[t - k:t].mean(),
                             "pre_drop": drop[t - k:t].mean(), "post_drop": drop[t + 1:t + 1 + k].mean()})
                break  # first streak per customer only
    ev = pd.DataFrame(rows)
    if ev.empty or ev.group.nunique() < 2:
        return {"identifiable": False, "reason": "not enough streak events"}
    tr, co = ev[ev.group == "entry"], ev[ev.group == "control"]
    did = float(tr.d_drop.mean() - co.d_drop.mean())
    did_n = float(tr.d_n.mean() - co.d_n.mean())
    rng = np.random.default_rng(seed)
    bs, bsn = [], []
    for _ in range(boot):
        a = tr.sample(len(tr), replace=True, random_state=rng.integers(1 << 31))
        c = co.sample(len(co), replace=True, random_state=rng.integers(1 << 31))
        bs.append(a.d_drop.mean() - c.d_drop.mean())
        bsn.append(a.d_n.mean() - c.d_n.mean())
    return {"identifiable": "proxy", "k": k,
            "definition": "first 3-lot winning streak of one firm per customer; entry = next lot won by a firm "
                          "never seen winning at this customer; control = incumbent wins again; "
                          "outcome = mean drop of 3 lots after minus 3 streak lots before (event lot excluded)",
            "n_entry_markets": int(len(tr)), "n_control_markets": int(len(co)),
            "entry_pre_drop": float(tr.pre_drop.mean()), "entry_post_drop": float(tr.post_drop.mean()),
            "control_pre_drop": float(co.pre_drop.mean()), "control_post_drop": float(co.post_drop.mean()),
            "did_drop": did, "did_drop_lo95": float(np.quantile(bs, 0.025)), "did_drop_hi95": float(np.quantile(bs, 0.975)),
            "did_n_participants": did_n, "did_n_lo95": float(np.quantile(bsn, 0.025)), "did_n_hi95": float(np.quantile(bsn, 0.975)),
            "why_not_pure_entry": "losing bidders' identities exist only in ~1,065 protocol lots; on etender deals "
                                  "only the winner is known, so a never-seen LOSING bidder cannot be detected"}


# ------------------------------------------------------------------ money
def savings(spec: dict, targets: dict[str, pd.DataFrame]) -> tuple[dict, int]:
    """spec = fitted main dummies spec (no control). Returns (totals per target set, number of red lots)."""
    df, (g1, g2) = spec["_df"], spec["_g"]
    y = df.price_drop.to_numpy(float)
    X, cols = design(df, "dummies", False)
    mk_code = {m: i for i, m in enumerate(pd.factorize(df.customer_stir)[1])}
    mo_code = {m: i for i, m in enumerate(pd.factorize(df.month)[1])}
    j4, j1, j3 = cols.index("n4p"), cols.index("n1"), cols.index("n3")

    def totals(beta):
        a, gm = fe_components(y - X @ beta, g1, g2)
        res = {}
        for name, t in targets.items():
            st = t.start_amount.to_numpy(float)
            act = t.price_drop.to_numpy(float)
            bn = np.select([t.n == 1, t.n == 2, t.n == 3], [beta[j1], 0.0, beta[j3]], beta[j4])
            eff = st * np.maximum(0, beta[j4] - bn)
            mi = t.customer_stir.map(mk_code)
            ti = t.month.map(mo_code)
            ok = (mi.notna() & ti.notna()).to_numpy()
            pred4 = np.full(len(t), np.nan)
            pred4[ok] = a[mi[ok].astype(int)] + gm[ti[ok].astype(int)] + beta[j4]
            pred4 = np.clip(pred4, 0, 0.95)
            lit = np.where(ok, st * np.maximum(0, pred4 - act), eff)  # fallback (no FE) = effect-only
            res[name] = (float(lit.sum()), float(eff.sum()), int(ok.sum()))
        return res

    point = totals(spec["_beta"])
    bt = [totals(b) for b in spec["_draws"] if np.isfinite(b).all()]
    out = {}
    for name, t in targets.items():
        lit = np.array([r[name][0] for r in bt])
        eff = np.array([r[name][1] for r in bt])
        out[name] = {
            "n_lots": int(len(t)), "start_amount_sum": float(t.start_amount.sum()),
            "date_min": str(pd.to_datetime(t.protocol_date).min().date()) if len(t) else None,
            "date_max": str(pd.to_datetime(t.protocol_date).max().date()) if len(t) else None,
            "n_participants": {str(k): int(v) for k, v in t.n.value_counts().sort_index().items()},
            "contract_value_sum": float((t.start_amount * (1 - t.price_drop)).sum()),
            "mean_actual_drop": float(t.price_drop.mean()) if len(t) else None,
            "lots_with_market_fe": point[name][2],
            "headline_expected_minus_actual": {"est": point[name][0], "lo95": float(np.quantile(lit, 0.025)),
                                               "hi95": float(np.quantile(lit, 0.975))},
            "conservative_effect_only": {"est": point[name][1], "lo95": float(np.quantile(eff, 0.025)),
                                         "hi95": float(np.quantile(eff, 0.975))},
        }
    out["_scored_at"] = time.strftime("%Y-%m-%d %H:%M", time.localtime((P / "lot_scores.parquet").stat().st_mtime))
    return out, int(len(targets["red"]))


def targets_from_scores() -> dict[str, pd.DataFrame]:
    ls = pd.read_parquet(P / "lot_scores.parquet")
    st = pd.read_parquet(P / "etender_deals.parquet", columns=["deal_id", "deal_status"])
    ls = ls.merge(st, on="deal_id", how="left")
    ls["n"] = ls.n_participants.astype(int)
    ls["month"] = pd.to_datetime(ls.protocol_date).dt.to_period("M").astype(str)
    ls = ls[ls.price_drop.between(0, 0.95) & (ls.start_amount > 0)]
    red = ls[ls.risk_level == "qizil"]
    lowc = ls[(ls.n <= 2) & (ls.price_drop < 0.01)]
    return {"red": red, "red_precontract": red[red.deal_status == PRECONTRACT],
            "low_comp_no_drop_all": lowc, "low_comp_no_drop_precontract": lowc[lowc.deal_status == PRECONTRACT]}


def _public(spec: dict) -> dict:
    return {k: v for k, v in spec.items() if not k.startswith("_")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=200)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--savings-only", action="store_true",
                    help="reuse cached coefficient draws; only recompute the savings for the current lot_scores (~1 min)")
    a = ap.parse_args()
    t0 = time.time()
    d, info = load_lots()
    d["cust_pg"] = d.customer_stir.astype(str) + "|" + d.pgroup.fillna("")
    sub = d[d.pgroup.notna()]
    cache = P / "entry_effect_cache.npz"
    if a.savings_only:
        res = json.loads((P / "entry_effect.json").read_text(encoding="utf-8"))
        main_d = fit_spec(d, "customer_stir", "dummies", False, 0, a.seed)
        c = np.load(cache)
        if int(c["n_lots"]) != main_d["n_lots"] or not np.allclose(c["beta"], main_d["_beta"]):
            raise SystemExit("etender data changed since the cached fit: run `python -m ml.entry_effect` (full)")
        main_d["_draws"] = c["draws"]
        res["savings_estimate"], res["lot_scores_red_count"] = savings(main_d, targets_from_scores())
        res["savings_recomputed_sec"] = round(time.time() - t0, 1)
        (P / "entry_effect.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(res["savings_estimate"], ensure_ascii=False, indent=1))
        return

    main_d = fit_spec(d, "customer_stir", "dummies", False, a.boot, a.seed)
    np.savez(cache, beta=main_d["_beta"], draws=main_d["_draws"], n_lots=main_d["n_lots"])
    specs = {
        "main_dummies": main_d,
        "main_linear": fit_spec(d, "customer_stir", "linear", False, a.boot, a.seed),
        "main_detail": fit_spec(d, "customer_stir", "detail", False, 0, a.seed),
        "control_log_start_dummies": fit_spec(d, "customer_stir", "dummies", True, a.boot, a.seed),
        "control_log_start_linear": fit_spec(d, "customer_stir", "linear", True, a.boot, a.seed),
        "subset_customer_x_pgroup_dummies": fit_spec(sub, "cust_pg", "dummies", False, a.boot, a.seed),
        "subset_customer_x_pgroup_linear": fit_spec(sub, "cust_pg", "linear", False, a.boot, a.seed),
        "subset_customer_only_dummies": fit_spec(sub, "customer_stir", "dummies", False, a.boot, a.seed),
    }
    raw_by_n = d.groupby(d.n.clip(upper=8)).price_drop.agg(["median", "mean", "count"])

    money, red_count = savings(main_d, targets_from_scores())
    ev = event_study(d, 3, a.boot, a.seed)

    res = {"generated_by": "python -m ml.entry_effect", "seed": a.seed, "bootstrap": a.boot, "data": info,
           "market_choice": "main = customer_stir (icppa product group links exactly via lot_number but covers only "
                            f"{info['icppa_linked_trades']:,} of {info['uzs_trades']:,} UZS trades); robustness = "
                            "customer x enkt 2-level group on the linked subset",
           "raw_drop_by_n": {str(k): {"median": float(r["median"]), "mean": float(r["mean"]), "count": int(r["count"])}
                             for k, r in raw_by_n.iterrows()},
           "specs": {k: _public(v) for k, v in specs.items()},
           "headline": {
               "plus_one_bidder_pp": specs["main_linear"]["coef"]["n_linear"],
               "two_to_four_plus_pp": specs["main_dummies"]["coef"]["n4p"],
               "units": "share of start price (0.01 = 1 percentage point)"},
           "event_study": ev, "savings_estimate": money,
           "lot_scores_red_count": red_count,
           "caveats": ["Observational within-market association, not a randomised effect: lots that attract more "
                       "bidders may differ (size, specification); the log(start) control and the product-group "
                       "subset are robustness checks.",
                       "Savings = ESTIMATE of potential savings had 4+ firms competed; not proven damage.",
                       "CIs from a cluster bootstrap over markets; in the savings range only the coefficients vary."]}
    res["runtime_sec"] = round(time.time() - t0, 1)
    (P / "entry_effect.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
