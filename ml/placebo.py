"""Placebo (permutation) test for the protocol pair/history signals of ml/engine_v2.py.

  python -m ml.placebo [--k 200] [--seed 42]

Question: how often would perennial_runner_up, cover_pair, decorative_bidder and commission_concentration
fire by chance if bidder identities were unrelated to each other and to the lot?

Method (replicates engine_v2.protocol_flags as of 2026-12-02 evening: binomial perennial_runner_up)
  * The four signals are re-implemented here with the SAME thresholds and the SAME prior-only, day-level
    logic as `engine_v2.protocol_flags` (state of a day becomes "history" only from the next day on).
    With the identity permutation the observed flags are reproduced exactly (checked against
    lot_scores.parquet when it carries the same columns).
  * Placebo: K permutations (seed 42). In each one the firm labels of the bid rows are shuffled across lots
    WITHIN strata = customer type x number of qualified priced bids x month; prices, winner/reserve flags,
    qualification and timestamps stay with their rows. A firm never appears twice in one lot (duplicates
    are repaired by swaps inside the stratum). Etender wins that belong to protocol lots follow the
    shuffled identity; wins on all other etender lots stay with the real firm (prior-wins history).
  * Sensitivity: the same test with strata = customer_stir x n_qualified (firms stay with their customer;
    keeps geography / specialisation, so it is the stricter null).
  * Per signal: observed fire rate, placebo mean and 2.5-97.5% band, empirical one-sided p-value
    (1 + #placebo >= observed) / (K + 1), and FP share estimate = placebo mean / observed (capped at 1).
  * 2-bidder pair test: lots with exactly 2 qualified priced bids; pairs with >= 3 joint such lots;
    statistic = number of such pairs and the share where the SAME firm won every joint lot.
Commission member names are hashed internally (composition key) and never written out.
Output: data/processed/placebo_results.json. Results are risk-signal diagnostics, not accusations.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from ml.inn_profile import norm as firm_key

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
SIGNALS = ["perennial_runner_up", "cover_pair", "decorative_bidder", "commission_concentration",
           "perennial_runner_up_legacy"]  # legacy = earlier "reserve >= 2 and never won" rule (model_v2 doc before the binomial test)


def _name_norm(s: pd.Series) -> pd.Series:
    """Same as engine_v2.norm (used only for the commission composition hash)."""
    return (s.fillna("").astype(str).str.upper().str.replace(r"[\"'`«»“”]", "", regex=True)
            .str.replace(r"\s+", " ", regex=True).str.strip())


# ------------------------------------------------------------------ data preparation
def load(exclude_customers: frozenset = frozenset()) -> dict:
    """exclude_customers: customer STIRs whose protocol lots are left out (their etender wins stay as history)."""
    bids = pd.read_parquet(P / "protocol_bids.parquet").reset_index(drop=True)
    lots = pd.read_parquet(P / "protocol_lots.parquet")
    com = pd.read_parquet(P / "protocol_commission.parquet")
    deals = pd.read_parquet(P / "etender_deals.parquet",
                            columns=["trade_id", "winner_name", "protocol_date", "customer_type", "customer_stir"])
    if exclude_customers:
        cs = deals.drop_duplicates("trade_id").set_index("trade_id").customer_stir.astype(str)
        lots = lots[~lots.trade_id.map(cs).isin(exclude_customers)]

    bids["firm"] = firm_key(bids.bidder_name).to_numpy()
    firms = pd.Index(sorted(set(bids.firm) | set(firm_key(deals.winner_name))))
    fid = {f: i for i, f in enumerate(firms)}
    row_firm = bids.firm.map(fid).to_numpy()

    voting = com[com.role.isin(["Komissiya raisi", "Komissiya a'zosi"])]
    comp = voting.groupby("trade_id").full_name.apply(
        lambda x: hashlib.sha256("|".join(sorted(_name_norm(x))).encode()).hexdigest()[:10]).to_dict()

    deals["firm"] = firm_key(deals.winner_name).map(fid).to_numpy()
    deals["day"] = pd.to_datetime(deals.protocol_date).dt.normalize()
    prot_ids = set(lots.trade_id)
    base = deals[~deals.trade_id.isin(prot_ids)]
    base_wins = {f: sorted(g.day) for f, g in base.groupby("firm")}

    lots = lots.sort_values("protocol_datetime", kind="stable").reset_index(drop=True)
    lots["day"] = pd.to_datetime(lots.protocol_datetime).dt.normalize()
    ctype = deals.drop_duplicates("trade_id").set_index("trade_id").customer_type
    cstir = deals.drop_duplicates("trade_id").set_index("trade_id").customer_stir
    rows_by_lot = bids.groupby("trade_id").indices
    qual = (bids.qualified.fillna(False) & bids.price_total.notna()).to_numpy()
    price = bids.price_total.to_numpy(float)
    is_w = bids.is_winner.fillna(False).to_numpy(bool)
    is_r = bids.is_reserve.fillna(False).to_numpy(bool)

    L = []
    # etender wins inside protocol lots: map to the bid row of the same firm (follows the shuffle)
    prot_deals = deals[deals.trade_id.isin(prot_ids)]
    pd_by_lot = {t: g for t, g in prot_deals.groupby("trade_id")}
    linked_wins, unlinked = [], []  # (row_idx, day) / (firm, day)
    for r in lots.itertuples():
        idx = rows_by_lot.get(r.trade_id, np.array([], dtype=int))
        idx = np.asarray(idx, dtype=int)
        q = idx[qual[idx]]
        q = q[np.argsort(price[q], kind="stable")]
        w = q[is_w[q]]
        L.append({"tid": r.trade_id, "day": r.day, "st": r.start_amount, "rows": idx, "q": q,
                  "win_row": int(w[0]) if len(w) else None, "losers": q[~is_w[q]],
                  "comp": comp.get(r.trade_id), "nq": len(q),
                  "stratum": (str(ctype.get(r.trade_id, "?")), int(min(len(q), 4)), r.day.strftime("%Y-%m")),
                  "stratum_cust": (str(cstir.get(r.trade_id, "?")), int(min(len(q), 4))),
                  "cust": str(cstir.get(r.trade_id, "?"))})
        g = pd_by_lot.get(r.trade_id)
        if g is not None:
            for f, d in zip(g.firm, g.day):
                hit = [i for i in idx if row_firm[i] == f]
                if hit:
                    linked_wins.append((hit[0], d))
                else:
                    unlinked.append((f, d))
    for f, d in unlinked:
        base_wins.setdefault(f, []).append(d)
    for f in base_wins:
        base_wins[f].sort()
    return {"bids": bids, "row_firm": row_firm, "price": price, "is_r": is_r, "lots": L,
            "base_wins": base_wins, "linked_wins": linked_wins, "n_firms": len(firms)}


_BCACHE: dict = {}


def _binom_cdf(w: int, k: int, p: float) -> float:
    key = (w, k, round(p, 12))
    if key not in _BCACHE:
        from scipy.stats import binom
        _BCACHE[key] = float(binom.cdf(w, k, p))
    return _BCACHE[key]


# ------------------------------------------------------------------ signals (engine_v2 logic, same thresholds)
def compute_flags(D: dict, rf: np.ndarray) -> np.ndarray:
    """rf = firm id per bid row (identity or permuted). Returns (n_lots, len(SIGNALS)) int flags."""
    price, is_r, L, base = D["price"], D["is_r"], D["lots"], D["base_wins"]
    extra = defaultdict(list)
    for i, d in D["linked_wins"]:
        extra[rf[i]].append(d)
    for f in extra:
        extra[f].sort()

    def prior_wins(f, day):
        n = 0
        b = base.get(f)
        if b:
            n += bisect.bisect_left(b, day)
        e = extra.get(f)
        if e:
            n += bisect.bisect_left(e, day)
        return n

    reserve, loser_n, decor_n = defaultdict(int), defaultdict(int), defaultdict(int)
    part_n, win_n, p_sum = defaultdict(int), defaultdict(int), defaultdict(float)
    pair_hist, comp_hist = defaultdict(list), defaultdict(list)
    out = np.zeros((len(L), len(SIGNALS)), dtype=np.int8)

    def perennial(f, day):
        # engine_v2 binomial rule: >= 3 prior protocol lots, >= 2 as reserve, P(X <= wins) < 0.05 under the
        # fair chance 1/n_bidders, and wins over all deals <= protocol wins + 1
        k = part_n[f]
        if k < 3 or reserve[f] < 2:
            return False
        return _binom_cdf(win_n[f], k, p_sum[f] / k) < 0.05 and prior_wins(f, day) <= win_n[f] + 1
    pending, cur_day = [], None
    for k, lot in enumerate(L):
        day = lot["day"]
        if day != cur_day:
            for upd in pending:
                upd()
            pending, cur_day = [], day
        rows, losers, st = lot["rows"], lot["losers"], lot["st"]
        win = rf[lot["win_row"]] if lot["win_row"] is not None else None
        wp = price[lot["win_row"]] if win is not None else None
        out[k, 0] = int(any(perennial(rf[i], day) for i in rows))
        out[k, 4] = int(any(reserve[rf[i]] >= 2 and prior_wins(rf[i], day) == 0 for i in rows))
        cover = 0
        if win is not None:
            for i in losers:
                gap = price[i] / wp - 1 if wp else np.nan
                key = (win, rf[i]) if win <= rf[i] else (rf[i], win)
                hist = pair_hist[key]
                if hist and all(h[0] == win and h[1] <= 0.05 for h in hist) and gap <= 0.05:
                    cover = 1
        out[k, 1] = cover
        out[k, 2] = int(any(loser_n[rf[i]] >= 2 and decor_n[rf[i]] / loser_n[rf[i]] >= 0.8
                            and st and price[i] / st >= 0.99 for i in losers))
        c = lot["comp"]
        ch = comp_hist[c] if c else []
        out[k, 3] = int(win is not None and len(ch) >= 5 and ch.count(win) / len(ch) >= 0.5)

        nb = max(len(lot["q"]), 1)

        def upd(rows=rows, losers=losers, win=win, wp=wp, st=st, c=c, q=lot["q"], nb=nb):
            for i in rows:
                f = rf[i]
                reserve[f] += int(any(is_r[j] for j in rows if rf[j] == f))
            for i in q:
                f = rf[i]
                part_n[f] += 1
                p_sum[f] += 1.0 / nb
                win_n[f] += int(f == win)
            for i in losers:
                f = rf[i]
                loser_n[f] += 1
                decor_n[f] += int(bool(st) and price[i] / st >= 0.99)
                if win is not None:
                    key = (win, f) if win <= f else (f, win)
                    pair_hist[key].append((win, price[i] / wp - 1))
            if c and win is not None:
                comp_hist[c].append(win)
        pending.append(upd)
    return out


def pair_stats(D: dict, rf: np.ndarray, min_joint: int = 3) -> dict:
    """Lots with exactly 2 qualified priced bids: pairs with >= min_joint joint lots, same-winner share."""
    joint = defaultdict(list)
    for lot in D["lots"]:
        if lot["nq"] != 2 or lot["win_row"] is None:
            continue
        a, b = rf[lot["q"][0]], rf[lot["q"][1]]
        if a == b:
            continue
        joint[(min(a, b), max(a, b))].append(rf[lot["win_row"]])
    rep = {k: v for k, v in joint.items() if len(v) >= min_joint}
    same = sum(len(set(v)) == 1 for v in rep.values())
    # analytic coin-flip benchmark for the same pairs: P(one firm wins all c lots) = 2 * 0.5^c
    coin = float(np.mean([2 * 0.5 ** len(v) for v in rep.values()])) if rep else float("nan")
    return {"n_pairs": len(rep), "n_same_winner": same,
            "share_same_winner": same / len(rep) if rep else float("nan"),
            "coinflip_expected_share": coin,
            "joint_lots": [len(v) for v in rep.values()]}


# ------------------------------------------------------------------ permutation
def permute(D: dict, rng: np.random.Generator, key: str = "stratum") -> tuple[np.ndarray, int]:
    rf = D["row_firm"].copy()
    strata = defaultdict(list)
    for k, lot in enumerate(D["lots"]):
        strata[lot[key]].append(k)
    unresolved = 0
    for ks in strata.values():
        rows = np.concatenate([D["lots"][k]["rows"] for k in ks]) if ks else np.array([], int)
        if len(ks) < 2 or len(rows) < 2:
            continue
        rf[rows] = rf[rng.permutation(rows)]
        # repair: no firm twice in the same lot
        lot_of = {int(i): k for k in ks for i in D["lots"][k]["rows"]}
        for k in ks:
            r = D["lots"][k]["rows"]
            for _ in range(50):
                vals, cnt = np.unique(rf[r], return_counts=True)
                dup = vals[cnt > 1]
                if not len(dup):
                    break
                i = int(r[np.where(rf[r] == dup[0])[0][1]])
                j = int(rows[rng.integers(len(rows))])
                kj = lot_of[j]
                if kj == k:
                    continue
                rj = D["lots"][kj]["rows"]
                if rf[j] in set(rf[r]) or rf[i] in set(rf[rj]):
                    continue
                rf[i], rf[j] = rf[j], rf[i]
            else:
                unresolved += 1
    return rf, unresolved


def _n_customers(D: dict, flags: np.ndarray) -> np.ndarray:
    """Distinct customers with >= 1 fire, per signal."""
    cust = np.array([l["cust"] for l in D["lots"]])
    return np.array([len(set(cust[flags[:, j] == 1])) for j in range(flags.shape[1])])


def concentration(D: dict, obs: np.ndarray) -> dict:
    """Fires per distinct customer (no customer identities in the output)."""
    cust = pd.Series([l["cust"] for l in D["lots"]])
    out = {}
    for j, s in enumerate(SIGNALS):
        c = cust[obs[:, j] == 1].value_counts()
        out[s] = {"fires": int(c.sum()), "distinct_customers": int(len(c)),
                  "top_customer_fires": int(c.iloc[0]) if len(c) else 0,
                  "top_customer_share": float(c.iloc[0] / c.sum()) if len(c) else None,
                  "top3_customers_share": float(c.iloc[:3].sum() / c.sum()) if len(c) else None,
                  "fires_per_customer": float(c.sum() / len(c)) if len(c) else None}
    return out


def run(D: dict, obs: np.ndarray, obs_pairs: dict, key: str, definition: str, k: int, seed: int) -> dict:
    n = len(D["lots"])
    rng = np.random.default_rng(seed)
    sims, psims, unres = np.zeros((k, len(SIGNALS))), [], []
    simc = np.zeros((k, len(SIGNALS)))
    for b in range(k):
        rf, u = permute(D, rng, key)
        fl = compute_flags(D, rf)
        sims[b] = fl.mean(axis=0)
        simc[b] = _n_customers(D, fl)
        psims.append(pair_stats(D, rf))
        unres.append(u)
    obsc = _n_customers(D, obs)
    strata = defaultdict(int)
    for lot in D["lots"]:
        strata[lot[key]] += 1
    res = {"strata_definition": definition, "n_strata": len(strata),
           "lots_in_singleton_strata": int(sum(v for v in strata.values() if v == 1)),
           "unresolved_duplicate_lots_mean": float(np.mean(unres)), "signals": {}}
    for j, s in enumerate(SIGNALS):
        o = float(obs[:, j].mean())
        m = float(sims[:, j].mean())
        hi = float(np.quantile(sims[:, j], 0.975))
        res["signals"][s] = {
            "observed_fires": int(obs[:, j].sum()), "observed_rate": o,
            "placebo_mean_rate": m, "placebo_mean_fires": m * n,
            "placebo_lo95": float(np.quantile(sims[:, j], 0.025)), "placebo_hi95": hi,
            "p_value": float((1 + (sims[:, j] >= o).sum()) / (k + 1)),
            "fp_share_estimate": float(min(1.0, m / o)) if o > 0 else None,
            "inside_placebo_band": bool(o <= hi),
            # cluster level: distinct customers with >= 1 fire, observed vs placebo
            "observed_customers": int(obsc[j]), "placebo_customers_mean": float(simc[:, j].mean()),
            "placebo_customers_lo95": float(np.quantile(simc[:, j], 0.025)),
            "placebo_customers_hi95": float(np.quantile(simc[:, j], 0.975)),
            "p_value_customers": float((1 + (simc[:, j] >= obsc[j]).sum()) / (k + 1)),
        }
    np_ = np.array([p["n_pairs"] for p in psims], float)
    sh = np.array([p["share_same_winner"] for p in psims], float)
    shv = sh[~np.isnan(sh)]
    res["pair_test"] = {
        "definition": "lots with exactly 2 qualified priced bids; pairs with >= 3 joint lots; "
                      "share of pairs where the same firm won every joint lot",
        "observed_n_pairs": obs_pairs["n_pairs"], "observed_n_same_winner": obs_pairs["n_same_winner"],
        "observed_share_same_winner": obs_pairs["share_same_winner"],
        "observed_coinflip_expected_share": obs_pairs["coinflip_expected_share"],
        "observed_joint_lots_max": int(max(obs_pairs["joint_lots"])) if obs_pairs["joint_lots"] else 0,
        "placebo_n_pairs_mean": float(np_.mean()), "placebo_n_pairs_lo95": float(np.quantile(np_, 0.025)),
        "placebo_n_pairs_hi95": float(np.quantile(np_, 0.975)),
        "p_value_n_pairs": float((1 + (np_ >= obs_pairs["n_pairs"]).sum()) / (k + 1)),
        "placebo_share_same_winner_mean": float(shv.mean()) if len(shv) else None,
        "placebo_share_same_winner_lo95": float(np.quantile(shv, 0.025)) if len(shv) else None,
        "placebo_share_same_winner_hi95": float(np.quantile(shv, 0.975)) if len(shv) else None,
        "placebo_perms_with_pairs": int(len(shv)),
        "p_value_share": float((1 + (shv >= obs_pairs["share_same_winner"]).sum()) / (len(shv) + 1)) if len(shv) else None,
    }
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=200)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    t0 = time.time()
    D = load()
    n = len(D["lots"])
    obs = compute_flags(D, D["row_firm"])
    obs_pairs = pair_stats(D, D["row_firm"])

    # consistency check vs the engine output (same trade ids)
    check = {}
    ls_path = P / "lot_scores.parquet"
    if ls_path.exists():
        ls = pd.read_parquet(ls_path)
        cols = [f"f_{s}" for s in SIGNALS[:4]]
        if set(cols) <= set(ls.columns) and "has_protocol" in ls:
            ls = ls[ls.has_protocol].drop_duplicates("trade_id").set_index("trade_id")
            mine = pd.DataFrame(obs, columns=SIGNALS, index=[l["tid"] for l in D["lots"]]).reindex(ls.index)
            check = {s: {"engine_fires": int(ls[f"f_{s}"].sum()), "placebo_module_fires": int(mine[s].sum()),
                         "agree_share": float((ls[f"f_{s}"].to_numpy() == mine[s].to_numpy()).mean())} for s in SIGNALS[:4]}

    # base rate behind decorative_bidder: share of losing qualified bids at >= 99% of the start price
    lb = [D["price"][i] / l["st"] >= 0.99 for l in D["lots"] if l["st"] for i in l["losers"]]
    res = {"generated_by": "python -m ml.placebo", "k": a.k, "seed": a.seed, "n_lots": n,
           "n_bid_rows": int(len(D["row_firm"])), "engine_check": check,
           "losing_bids_at_start_price_share": float(np.mean(lb)) if lb else None,
           "customer_concentration": concentration(D, obs)}
    # main specification at top level (dashboard reads 'signals' / 'pair_test')
    MAIN = "customer_type x n_qualified_priced_bids (capped at 4) x month"
    res.update(run(D, obs, obs_pairs, "stratum", MAIN, a.k, a.seed))
    res["sensitivity_same_customer"] = run(
        D, obs, obs_pairs, "stratum_cust",
        "customer_stir x n_qualified_priced_bids (capped at 4), all months: firms stay with the same customer "
        "(keeps geography/specialisation; stricter null)", a.k, a.seed)
    # leave-the-top-customer-out: the customer with most fires over the 4 engine signals (identity never written)
    fires = defaultdict(int)
    for lot, row in zip(D["lots"], obs[:, :4]):
        fires[lot["cust"]] += int(row.sum())
    top = max(fires, key=fires.get)
    D2 = load(frozenset({top}))
    obs2 = compute_flags(D2, D2["row_firm"])
    loo = run(D2, obs2, pair_stats(D2, D2["row_firm"]), "stratum", MAIN, a.k, a.seed)
    loo.update(n_lots=len(D2["lots"]), excluded="the single customer with the most fires (pseudonymised: "
               "'bitta viloyat buyurtmachisi')", excluded_lots=n - len(D2["lots"]),
               customer_concentration=concentration(D2, obs2))
    res["leave_top_customer_out"] = loo
    res["runtime_sec"] = round(time.time() - t0, 1)
    (P / "placebo_results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
