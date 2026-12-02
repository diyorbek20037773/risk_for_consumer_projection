"""Query logic behind the endpoints (pure functions over the cached frames)."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from . import i18n as I
from . import labels as L
from .masking import alias_for, is_person
from .store import RULE_KEYS, cache, clean_stir, fold, lots, protocols

LIST_COLS = [
    "deal_id", "trade_id", "lot_number", "date_str", "title", "customer_name", "customer_stir",
    "winner_name", "winner_stir", "start_amount", "contract_amount", "n_participants", "price_drop",
    "risk_score", "risk_level", "reasons",
    # fields needed to render explanations in ru/en (same rules as ml/engine.py)
    "cust_prior_lots", "winner_share_at_customer", "winner_prior_wins", "winner_prior_lowdrop_rate", "pair_prior_wins",
    "expected_drop", "anomaly_gated", "top_anomaly_feature",
    "r_low_comp_no_drop", "r_captive_customer", "r_winner_never_discounts", "r_single_bidder", "r_repeat_pair",
    "r_drop_below_expected",
    # v2 model (optional columns)
    "signals_json", "score_supplier", "score_customer", "has_protocol", "n_indicators", "queue_rank",
]


def present(df: pd.DataFrame, cols: list[str]) -> list[str]:
    """Columns that exist in df (v1/v2 model files differ)."""
    return [c for c in cols if c in df.columns]
RULE_ORDER = ["low_comp_no_drop", "captive_customer", "winner_never_discounts", "single_bidder", "repeat_pair",
              "drop_below_expected"]


# ---------------------------------------------------------------- utils
def clean(v: Any) -> Any:
    """Make a scalar JSON-safe (NaN -> None, numpy -> python)."""
    if v is None:
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, pd.Timestamp):
        return None if pd.isna(v) else v.strftime("%Y-%m-%dT%H:%M:%S")
    if v is pd.NA or v is pd.NaT:
        return None
    return v


def entity(name: Any, stir: Any, person: bool, alias: str, mask: bool) -> tuple[str, str]:
    name = "" if name is None or (isinstance(name, float) and math.isnan(name)) else str(name)
    stir = clean_stir(stir)
    if mask and person:
        a = alias or alias_for(stir or name)
        return a, a
    return name, stir


def split_reasons(s: str) -> list[str]:
    return [x.strip() for x in str(s or "").split(" | ") if x.strip()]


def _num(v: Any, default: float = 0.0) -> float:
    v = clean(v)
    return default if v is None else float(v)


def _reason_params(r: dict) -> dict:
    return {
        "n": int(_num(r.get("n_participants"))), "drop": _num(r.get("price_drop")), "cust_lots": int(_num(r.get("cust_prior_lots"))),
        "share": _num(r.get("winner_share_at_customer")), "wins": int(_num(r.get("winner_prior_wins"))),
        "lowdrop": _num(r.get("winner_prior_lowdrop_rate")), "pair": int(_num(r.get("pair_prior_wins"))),
        "expected": _num(r.get("expected_drop")),
    }


def reason_codes(r: dict) -> list[tuple[str, dict]]:
    """Explanation codes in the same order/logic as ml/engine.py explain()."""
    active = [k for k in RULE_ORDER if r.get(f"r_{k}")]
    if "low_comp_no_drop" in active and "single_bidder" in active:
        active.remove("single_bidder")
    p = _reason_params(r)
    codes = [(k, p) for k in active]
    if _num(r.get("anomaly_gated")) >= 0.9:
        feat = r.get("top_anomaly_feature") or ""
        codes.append(("anomaly", {"feature": I.t("features").get(feat, feat)}))
    if not codes and split_reasons(r.get("reasons", "")):
        codes.append(("weak", {}))
    return codes[:3]


def _points(x: dict) -> int:
    v = x.get("points")
    try:
        return int(v) if v is not None else 0
    except (TypeError, ValueError):
        return 0


def _observed(x: dict) -> bool:
    """A reason shown as "kuzatuvda": the indicator carries 0 points (not validated yet)."""
    if "observed_only" in x:
        return bool(x.get("observed_only"))
    return "points" in x and _points(x) == 0


def signals(r: dict) -> list[dict]:
    """v2 model signals [{key, route, weight, points, observed_only, text, check, vm653}]: point-carrying
    indicators first (most points first), observed-only last; [] for v1 files."""
    import json

    sj = r.get("signals_json")
    if not sj or (isinstance(sj, float) and math.isnan(sj)):
        return []
    try:
        out = json.loads(sj)
    except (TypeError, ValueError):
        return []
    return sorted(out, key=lambda x: (_observed(x), -_points(x), -float(x.get("weight", 0) or 0)))


_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def signal_text(sig: dict, r: dict) -> str:
    """One signal as a sentence in the current language (uz: the model's own text, decimal comma)."""
    if I.cur() == "uz" and sig.get("text"):
        return I.uz_reason_cleanup(sig["text"], None)
    tmpl = I.t("reason")
    key = sig.get("key", "")
    if key in tmpl:
        if key in RULE_ORDER:
            return tmpl[key](_reason_params(r))
        return tmpl[key]({"nums": _NUM_RE.findall(sig.get("text") or "")})
    return I.uz_reason_cleanup(sig.get("text", key), None)


def check_text(sig: dict) -> str:
    """The signal's "what to check" step in the current language (uz: the engine's own text)."""
    key = sig.get("key", "")
    if I.cur() != "uz":
        c = I.CHECKS.get(I.cur(), {}).get(key)
        if c:
            return c
    return I.uz_reason_cleanup(sig.get("check", ""), None) if sig.get("check") else ""


def ind_label(key: str) -> str:
    return I.IND_LABELS.get(I.cur(), I.IND_LABELS["uz"]).get(key) or I.IND_LABELS["uz"].get(key, key)


def reason_items(r: dict, route: str | None = None, top: int | None = None) -> list[dict]:
    """Signals as the points table rows {key, label, route, points, observed_only, text, check, vm653};
    point-carrying indicators first. `top=None` returns all of them."""
    sigs = signals(r)
    if route:
        sigs = [x for x in sigs if x.get("route") == route]
    if top is not None:
        sigs = sigs[:top]
    return [{"key": x.get("key", ""), "label": ind_label(x.get("key", "")), "route": x.get("route", ""),
             "points": _points(x), "observed_only": _observed(x), "text": signal_text(x, r),
             "check": check_text(x), "vm653": x.get("vm653") or ""} for x in sigs]


def checks_for(r: dict, route: str | None = None) -> list[str]:
    """All distinct check steps of the lot's signals (optionally one route only), strongest first."""
    out: list[str] = []
    for x in signals(r):
        if route and x.get("route") != route:
            continue
        c = check_text(x).strip()
        if c and c not in out:
            out.append(c)
    return out


def reasons_for(r: dict, route: str | None = None) -> list[str]:
    sigs = signals(r)
    if sigs:
        if route:
            sigs = [x for x in sigs if x.get("route") == route]
        return [signal_text(x, r) for x in sigs[:3]]
    if route:
        return []
    raw = split_reasons(r.get("reasons", ""))
    if not raw:
        return []
    feat = r.get("top_anomaly_feature") or ""
    if I.cur() == "uz" or "r_low_comp_no_drop" not in r:
        return [I.uz_reason_cleanup(x, I.tr("uz", "features").get(feat, feat) if feat else None) for x in raw]
    tmpl = I.t("reason")
    return [tmpl[k](p) for k, p in reason_codes(r)]


def lot_item(r: dict, mask: bool, has_protocol: bool | None = None) -> dict:
    cn, cs = entity(r["customer_name"], r["customer_stir"], r["customer_is_person"], r["customer_alias"], mask)
    wn, ws = entity(r["winner_name"], r["winner_stir"], r["winner_is_person"], r["winner_alias"], mask)
    reasons = reasons_for(r)
    out = {
        "deal_id": clean(r["deal_id"]),
        "trade_id": clean(r["trade_id"]),
        "lot_number": r["lot_number"],
        "protocol_date": r["date_str"],
        "title": r["title"],
        "customer_name": cn,
        "customer_stir": cs,
        "winner_name": wn,
        "winner_stir": ws,
        "winner_masked": bool(mask and r["winner_is_person"]),
        "start_amount": clean(r["start_amount"]),
        "contract_amount": clean(r["contract_amount"]),
        "n_participants": clean(r["n_participants"]),
        "price_drop": clean(r["price_drop"]),
        "risk_score": clean(r["risk_score"]),
        "risk_level": r["risk_level"],
        "top_reason": reasons[0] if reasons else "",
    }
    if "n_indicators" in r:
        out["n_indicators"] = int(_num(r.get("n_indicators")))
    if "queue_rank" in r and clean(r.get("queue_rank")) is not None:
        out["queue_rank"] = int(_num(r.get("queue_rank")))
    if has_protocol is not None:
        out["has_protocol"] = has_protocol
    return out


# ---------------------------------------------------------------- filters
@dataclass
class LotFilter:
    level: str | None = None
    q: str | None = None
    customer_stir: str | None = None
    winner_stir: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    min_score: int | None = None
    region: str | None = None


def _resolve_stir(s: str | None) -> str | None:
    if not s:
        return None
    s = s.strip()
    if s.upper().startswith("YTT-"):
        return lots().alias_to_stir.get(s, s)
    return clean_stir(s) or s


def apply_filter(f: LotFilter, mask: bool) -> pd.DataFrame:
    d = lots().df
    m = np.ones(len(d), dtype=bool)
    if f.level in ("qizil", "yashil"):
        m &= (d["risk_level"] == f.level).to_numpy()
    if f.min_score is not None:
        m &= (d["risk_score"] >= f.min_score).to_numpy()
    cs = _resolve_stir(f.customer_stir)
    if cs:
        m &= (d["customer_stir"] == cs).to_numpy()
    ws = _resolve_stir(f.winner_stir)
    if ws:
        m &= (d["winner_stir"] == ws).to_numpy()
    if f.date_from:
        m &= (d["protocol_date"] >= pd.Timestamp(f.date_from)).to_numpy()
    if f.date_to:
        m &= (d["protocol_date"] < pd.Timestamp(f.date_to) + pd.Timedelta(days=1)).to_numpy()
    if f.region:
        from .regions import region_of_lots

        reg = region_of_lots().to_numpy()
        m &= (reg == "") if f.region == "unmapped" else (reg == f.region)
    if f.q and f.q.strip():
        fq = fold(f.q)
        col = "_qm" if mask else "_q"
        sub = d.loc[m, col]
        hit = sub.str.contains(fq, regex=False).to_numpy()
        idx = np.flatnonzero(m)
        m[:] = False
        m[idx[hit]] = True
    return d[m]


SORTS = {
    "score": ["risk_score", "_amount"],
    "date": ["protocol_date"],
    "amount": ["_amount"],
}


def list_lots(f: LotFilter, sort: str, order: str, limit: int, offset: int, mask: bool) -> dict:
    d = apply_filter(f, mask)
    total = len(d)
    keys = SORTS.get(sort, SORTS["score"])
    asc = order == "asc"
    if total:
        # argsort on the filtered frame only; stable so ties keep a deterministic order
        d = d.sort_values(keys + ["deal_id"], ascending=[asc] * len(keys) + [False], kind="stable")
    page = d.iloc[offset: offset + limit]
    pt = protocols().trade_ids
    cols = present(page, LIST_COLS + ["customer_is_person", "customer_alias", "winner_is_person", "winner_alias"])
    items = [lot_item(r, mask, int(r["trade_id"]) in pt) for r in page[cols].to_dict("records")]
    return {"total": total, "limit": limit, "offset": offset, "items": items}


# ---------------------------------------------------------------- overview
def _overview_base() -> dict:
    d = lots().df
    dedup = ~d.duplicated(["trade_id", "contract_amount"])
    amt = d["_amount"].where(dedup, 0.0)
    red = d["risk_level"] == "qizil"
    total = len(d)
    n_red = int(red.sum())
    by_year = (
        pd.DataFrame({"year": d["year"], "red": red, "amt": amt, "red_amt": amt.where(red, 0.0)})
        .groupby("year").agg(total=("red", "size"), red=("red", "sum"), amount=("amt", "sum"), red_amount=("red_amt", "sum"))
        .reset_index()
    )
    by_month = (
        pd.DataFrame({"month": d["month"], "red": red, "red_amt": amt.where(red, 0.0)})
        .groupby("month").agg(total=("red", "size"), red=("red", "sum"), red_amount=("red_amt", "sum"))
        .reset_index()
    )
    by_month["red_share"] = by_month["red"] / by_month["total"]
    rd = d[red]
    ramt = amt[red]
    cust_total = d.groupby("customer_stir").size()
    tc = (
        pd.DataFrame({"stir": rd["customer_stir"], "amt": ramt})
        .groupby("stir").agg(red=("amt", "size"), red_amount=("amt", "sum"))
        .sort_values(["red", "red_amount"], ascending=False).head(10).reset_index()
    )
    first = d.drop_duplicates("customer_stir").set_index("customer_stir")
    top_customers = []
    for r in tc.itertuples(index=False):
        row = first.loc[r.stir]
        top_customers.append({
            "customer_stir": r.stir, "customer_name": row["customer_name"],
            "customer_is_person": bool(row["customer_is_person"]), "customer_alias": row["customer_alias"],
            "red": int(r.red), "red_amount": float(r.red_amount), "total": int(cust_total.get(r.stir, 0)),
        })
    rule_rates = _indicator_rates(rd) if "signals_json" in d.columns else [
        {"key": k, "label": k, "rate": float(rd[f"r_{k}"].mean()) if n_red else 0.0,
         "count": int(rd[f"r_{k}"].sum())}
        for k in RULE_KEYS if f"r_{k}" in d
    ]
    rule_rates.sort(key=lambda x: -x["rate"])
    hist = np.histogram(d["risk_score"].clip(0, 100), bins=list(range(0, 101, 10)))
    score_hist = [{"from": int(hist[1][i]), "to": int(hist[1][i + 1]) - (0 if i == 9 else 1), "count": int(c)}
                  for i, c in enumerate(hist[0])]
    # one row per winner, so a single supplier does not fill the whole top-10
    top_red = (d[red].sort_values(["risk_score", "_amount"], ascending=False)
               .drop_duplicates(subset=["winner_stir", "winner_name"]).head(10))
    return {
        "total_lots": total,
        "red_count": n_red,
        "red_share": n_red / total if total else 0.0,
        "total_amount": float(amt.sum()),
        "red_amount": float(ramt.sum()),
        "red_threshold": None,  # model v2: no score threshold (qizil = >= 2 indicators + daily capacity)
        "date_min": d["protocol_date"].min().strftime("%Y-%m-%d") if total else None,
        "date_max": d["protocol_date"].max().strftime("%Y-%m-%d") if total else None,
        "n_customers": int(d["customer_stir"].nunique()),
        "n_winners": int(d.loc[d["winner_stir"] != "", "winner_stir"].nunique()),
        "by_year": [{k: clean(v) for k, v in r.items()} for r in by_year.to_dict("records")],
        "by_month": [{k: clean(v) for k, v in r.items()} for r in by_month.to_dict("records")],
        "score_hist": score_hist,
        "top_customers": top_customers,
        "rule_hit_rates_red": rule_rates,
        "_top_red": top_red,
    }


def _indicator_rates(rd: pd.DataFrame) -> list[dict]:
    """Share of red lots on which each point-carrying indicator fired (v2 signals_json)."""
    cnt: Counter = Counter()
    for sj in rd["signals_json"]:
        for x in signals({"signals_json": sj}):
            if not _observed(x):
                cnt[x.get("key", "")] += 1
    n = len(rd)
    return [{"key": k, "label": k, "rate": c / n if n else 0.0, "count": int(c)} for k, c in cnt.items() if k]


def _rule_label(key: str) -> str:
    rules = I.t("rules")
    return rules[key][0] if key in rules and key not in I.IND_LABELS["uz"] else ind_label(key)


def overview(mask: bool) -> dict:
    from .store import population_totals as totals
    from .store import totals as totals_file

    base = cache.derived("overview", ("lot_scores",), _overview_base)
    out = {k: v for k, v in base.items() if not k.startswith("_")}
    out["rule_hit_rates_red"] = [{**r, "label": _rule_label(r["key"])} for r in base["rule_hit_rates_red"]][:8]
    tf = totals_file()
    if tf:
        # Amounts always from totals.json (one definition of "contract amount" across pages).
        out["total_amount"] = float(tf.get("contract_amount_total", out["total_amount"]))
        if int(tf.get("red_total", -1)) == out["red_count"]:
            out["red_amount"] = float(tf.get("red_contract_amount", out["red_amount"]))
    tot = totals()
    out["totals_source"] = "computed"
    if tot:
        # Demo snapshot = all red lots + a green sample, so population figures come from totals.json.
        out["total_lots"] = int(tot.get("lots_total", out["total_lots"]))
        out["red_count"] = int(tot.get("red_total", out["red_count"]))
        out["red_share"] = float(tot.get("red_share", out["red_share"]))
        out["red_amount"] = float(tot.get("red_contract_amount", out["red_amount"]))
        out["total_amount"] = float(tot.get("contract_amount_total", out["total_amount"]))
        out["totals_source"] = "totals.json"
    out["model_note"] = (tot or {}).get("model", "vaqtinchalik baseline")
    out["baseline"] = True
    out["top_customers"] = []
    for c in base["top_customers"]:
        n, s = entity(c["customer_name"], c["customer_stir"], c["customer_is_person"], c["customer_alias"], mask)
        out["top_customers"].append({"customer_name": n, "customer_stir": s, "red": c["red"],
                                     "red_amount": c["red_amount"], "total": c["total"]})
    pt = protocols().trade_ids
    out["top_red_lots"] = [lot_item(r, mask, int(r["trade_id"]) in pt) for r in base["_top_red"].to_dict("records")]
    P = protocols()
    out["protocol_lots"] = int((tot or {}).get("protocols_total", len(P.trade_ids)))
    out["protocol_bids"] = int(len(P.bids))
    return out


# ---------------------------------------------------------------- protocol history
@dataclass
class BidHistory:
    n_bids: Counter
    n_wins: Counter
    n_second: Counter
    cobid: Counter            # frozenset pair -> trades together
    lost_to: Counter          # (loser, winner) -> count
    names: dict


def _build_history() -> BidHistory:
    b = protocols().bids
    hist = BidHistory(Counter(), Counter(), Counter(), Counter(), Counter(), {})
    if len(b) == 0:
        return hist
    for tid, g in b.groupby("trade_id"):
        nodes = list(dict.fromkeys(g["node_id"]))
        for n in nodes:
            hist.n_bids[n] += 1
        winners = g.loc[g["is_winner"].fillna(False).astype(bool), "node_id"].tolist()
        if not winners:
            r1 = g.loc[g["rank"] == 1, "node_id"].tolist()
            winners = r1
        for w in set(winners):
            hist.n_wins[w] += 1
        for n in set(g.loc[g["rank"] == 2, "node_id"]):
            hist.n_second[n] += 1
        for i, a in enumerate(nodes):
            for c in nodes[i + 1:]:
                hist.cobid[frozenset((a, c))] += 1
        for w in set(winners):
            for n in nodes:
                if n != w:
                    hist.lost_to[(n, w)] += 1
    for n, nm in zip(b["node_id"], b["bidder_name"]):
        hist.names.setdefault(n, nm)
    return hist


def history() -> BidHistory:
    return cache.derived("history", ("protocol_bids", "protocol_lots", "lot_scores"), _build_history)


def _winner_stats() -> dict:
    d = lots().df
    g = d[d["winner_stir"] != ""].groupby("winner_stir")
    wins = g.size()
    red = (d.loc[d["winner_stir"] != "", "risk_level"] == "qizil").groupby(d.loc[d["winner_stir"] != "", "winner_stir"]).sum()
    return {"wins": wins.to_dict(), "red": red.to_dict()}


def winner_stats() -> dict:
    return cache.derived("winner_stats", ("lot_scores",), _winner_stats)


def _fmt_pct(x: float) -> str:
    return I.loc_num(f"{x:+.1%}") if abs(x) < 0.1 else f"{x:+.0%}"


def bidders_table(trade_id: int, lot_row: dict, mask: bool) -> dict:
    P = protocols()
    g = P.bids[P.bids["trade_id"] == trade_id]
    if len(g) == 0:
        return {"available": False, "message": I.t("no_protocol"), "bidders": []}
    H = history()
    HT = I.t("hint")
    WS = winner_stats()
    g = g.sort_values(["rank", "final_score"], ascending=[True, False], na_position="last")

    def disp(row) -> str:
        return row["alias"] if (mask and row["is_person"]) else row["bidder_name"]

    win_rows = g[g["is_winner"].fillna(False).astype(bool)]
    if len(win_rows) == 0:
        win_rows = g[g["rank"] == 1]
    w = win_rows.iloc[0] if len(win_rows) else None
    w_price = None
    if w is not None:
        w_price = w["price_total"] if pd.notna(w.get("price_total")) else w.get("price_no_vat")
    lot_red = lot_row.get("risk_level") == "qizil"

    rows = []
    for _, r in g.iterrows():
        nid = r["node_id"]
        is_w = w is not None and nid == w["node_id"]
        codes: list[tuple[str, dict]] = []  # supplier–supplier codes except "red_wins" (customer-level history)
        if w is not None and not is_w:
            c = H.cobid.get(frozenset((nid, w["node_id"])), 0)
            lost = H.lost_to.get((nid, w["node_id"]), 0)
            if c >= 2 and lost >= c:
                codes.append(("never_beat", {"c": c}))
        nb, nw, n2 = H.n_bids.get(nid, 0), H.n_wins.get(nid, 0), H.n_second.get(nid, 0)
        if nb >= 3 and n2 / nb >= 0.8:
            codes.append(("always_second", {"nb": nb, "n2": n2}))
        elif nb >= 3 and nw == 0:
            codes.append(("never_won", {"nb": nb}))
        if pd.notna(r.get("submitted_at")):
            gaps = []
            for _, o in g.iterrows():
                if o["node_id"] == nid or pd.isna(o.get("submitted_at")):
                    continue
                mins = abs((r["submitted_at"] - o["submitted_at"]).total_seconds()) / 60
                if mins <= 10:
                    gaps.append((mins, disp(o)))
            if gaps:
                mins, other = min(gaps)
                codes.append(("time_gap", {"other": other, "mins": f"{mins:.0f}"}))
        ts = r.get("tech_score")
        if pd.notna(ts) and float(ts) > 0:
            same = [disp(o) for _, o in g.iterrows()
                    if o["node_id"] != nid and pd.notna(o.get("tech_score")) and float(o["tech_score"]) == float(ts)]
            if same:
                codes.append(("same_tech", {"other": same[0], "score": I.loc_num(f"{float(ts):g}")}))
        stir = r["stir"]
        red_wins = WS["red"].get(stir, 0) if stir else 0
        tot_wins = WS["wins"].get(stir, 0) if stir else 0
        if red_wins:
            codes.append(("red_wins", {"red": red_wins, "total": tot_wins}))
        hints = [HT[k](p) for k, p in codes]
        has_signal = bool(hints) or (is_w and lot_red)
        price = r["price_total"] if pd.notna(r.get("price_total")) else r.get("price_no_vat")
        diff = None
        if w_price and pd.notna(price) and not is_w and w_price > 0:
            diff = float(price) / float(w_price) - 1
        q = r.get("qualified")
        name, sid = entity(r["bidder_name"], stir, bool(r["is_person"]), r["alias"], mask)
        rows.append({
            "rank": clean(r.get("rank")),
            "name": name,
            "stir": sid or None,
            "node_id": (r["alias"] if (mask and r["is_person"]) else nid),
            "price_total": clean(price),
            "price_no_vat": clean(r.get("price_no_vat")),
            "price_diff": clean(diff),
            "tech_score": clean(r.get("tech_score")),
            "price_score": clean(r.get("price_score")),
            "final_score": clean(r.get("final_score")),
            "submitted_at": clean(r.get("submitted_at")),
            "qualified": None if (q is None or q is pd.NA) else bool(q),
            "disqualify_reason": (str(r["disqualify_reason"])[:300] if pd.notna(r.get("disqualify_reason")) else None),
            "is_winner": bool(is_w),
            "is_reserve": bool(r.get("is_reserve")) if pd.notna(r.get("is_reserve")) else False,
            "hints": hints,
            "hint_codes": [k for k, _ in codes],
            "has_signal": has_signal,
            "history": {"bids": nb, "wins": nw, "second": n2},
        })
    pl = P.lots.loc[trade_id] if trade_id in P.lots.index else None
    meta = {}
    if pl is not None:
        meta = {
            "protocol_datetime": clean(pl.get("protocol_datetime")),
            "eval_method": clean(pl.get("eval_method")),
            "min_score": clean(pl.get("min_score")),
            "commission_size": clean(pl.get("n_commission_parsed")),
            "start_amount": clean(pl.get("start_amount")),
        }
    return {"available": True, "bidders": rows, **meta}


def _pre_contract_ids() -> set:
    from . import labels as LB

    e = cache.table("etender_deals")
    if e is None or "deal_status" not in e.columns:
        return set()
    return set(int(x) for x in e.loc[e["deal_status"] == LB.PRE_CONTRACT_STATUS, "deal_id"].tolist())


def is_pre_contract(deal_id: Any) -> bool:
    """Protocol formed, contract not signed yet (etender deal_status, same rule as scripts/make_totals.py)."""
    try:
        return int(deal_id) in cache.derived("pre_contract_ids", ("etender_deals",), _pre_contract_ids)
    except (TypeError, ValueError):
        return False


def n_indicators(r: dict) -> int:
    if r.get("n_indicators") is not None and clean(r.get("n_indicators")) is not None:
        return int(_num(r.get("n_indicators")))
    return sum(1 for x in signals(r) if not _observed(x))


def recommendation(lot_row: dict, prot: dict) -> dict:
    R = I.t("rec")
    closing = I.t("closing")
    level = lot_row["risk_level"]
    pre = is_pre_contract(lot_row.get("deal_id"))
    n_ind = n_indicators(lot_row)
    if level != "qizil":
        if n_ind >= 2:
            return {"case": "green_capacity", "text": R["green_capacity"], "notes": []}
        if n_ind >= 1 or signals(lot_row) or split_reasons(lot_row.get("reasons", "")):
            return {"case": "green_watch", "text": R["green_watch"], "notes": []}
        return {"case": "green", "text": R["green"], "notes": []}
    bidders = prot.get("bidders", []) if prot.get("available") else []
    qualified = [b for b in bidders if b["qualified"] is not False]
    if bidders:
        others = [b for b in qualified if not b["is_winner"]]
        clean_alt = [b for b in others if not b["has_signal"]]
        if not others or not clean_alt:
            key = "no_competition_pre" if pre else "no_competition"
            return {"case": key, "text": R[key], "notes": [closing]}
    # The system never names or ranks an alternative winner (user decision); it points to the legal routes.
    key = "red_pre" if pre else "red"
    return {"case": key, "text": R[key], "notes": [closing]}


DETAIL_EXTRA = [
    "expected_drop", "anomaly_pct", "cust_prior_lots", "pair_prior_wins", "winner_prior_wins",
    "winner_share_at_customer", "winner_prior_lowdrop_rate", "cust_prior_single_rate", "is_budget",
]


def find_lot_rows(key: int) -> pd.DataFrame:
    """Rows for a trade_id, or for a full 14-digit lot number."""
    d = lots().df
    rows = d[d["trade_id"] == key]
    if len(rows) == 0:
        rows = d[d["lot_number"] == str(key)]
    return rows


def lot_detail(trade_id: int, deal_id: int | None, mask: bool) -> dict | None:
    from . import review

    rows = find_lot_rows(trade_id)
    if len(rows) == 0:
        return None
    trade_id = int(rows["trade_id"].iloc[0])
    if deal_id is not None and (rows["deal_id"] == deal_id).any():
        row = rows[rows["deal_id"] == deal_id].iloc[0]
    else:
        row = rows.sort_values("risk_score", ascending=False).iloc[0]
    r = row.to_dict()
    item = lot_item(r, mask)
    reasons = reasons_for(r)
    item["reasons"] = reasons
    items = reason_items(r)
    item["reason_items"] = items if items else [
        {"key": "", "label": "", "route": "", "points": 0, "observed_only": False, "text": x, "check": "", "vm653": ""}
        for x in reasons]
    from .pu import pu_view

    item["pu"] = pu_view(trade_id)
    # Committee checklist: every route's checks plus the AI pattern checks (deduplicated)
    allc = checks_for(r)
    for c in item["pu"]["checks"]:
        if c not in allc:
            allc.append(c)
    item["checks_all"] = allc
    from .pairs import pair_history

    item["pair"] = pair_history(trade_id)
    # price-axis callout is allowed only when a bid-level decorative/cover signal fired
    item["decorative_signal"] = any(x.get("key") in ("decorative_bidder", "cover_pair") for x in signals(r))
    RL = I.t("rules")
    item["rules"] = [
        {"key": k, "label": RL[k][0], "description": RL[k][1], "active": bool(r.get(f"r_{k}", 0))}
        for k in RULE_KEYS if f"r_{k}" in r
    ]
    n_ind = n_indicators(r)
    item["n_indicators"] = n_ind
    item["queue_rank"] = int(_num(r.get("queue_rank"))) if clean(r.get("queue_rank")) is not None else None
    item["pre_contract"] = is_pre_contract(r.get("deal_id"))
    item["verdict"] = I.t("verdict_red")(n_ind) if r["risk_level"] == "qizil" else I.t("verdict_green")(n_ind)
    item["red_threshold"] = None  # model v2 has no score threshold
    P = I.POINTS[I.cur()]
    item["score_label"] = P["score_label"]
    item["score_hint"] = P["score_hint"]
    item["observed_note"] = P["observed_note"]
    item["model_version"] = clean(r.get("model_version")) or "v1"
    item["features"] = {k: clean(r.get(k)) for k in DETAIL_EXTRA if k in r}
    taf = r.get("top_anomaly_feature") or ""
    anomaly_in_reasons = _num(r.get("anomaly_gated")) >= 0.9 and bool(reasons)
    # Show the anomaly factor once: either inside the reasons or as the separate note, not both.
    item["top_anomaly_feature"] = (
        {"key": taf, "label": I.t("features").get(taf, taf)} if taf and not anomaly_in_reasons else None
    )
    item["level_label"] = I.t("level").get(r["risk_level"], r["risk_level"])
    others = rows[rows["deal_id"] != row["deal_id"]]
    item["other_deals"] = [
        {"deal_id": int(o["deal_id"]),
         "winner_name": entity(o["winner_name"], o["winner_stir"], o["winner_is_person"], o["winner_alias"], mask)[0],
         "risk_score": int(o["risk_score"]), "risk_level": o["risk_level"], "contract_amount": clean(o["contract_amount"])}
        for _, o in others.iterrows()
    ]
    prot = bidders_table(int(trade_id), r, mask)
    item["protocol"] = prot
    item["recommendation"] = recommendation(r, prot)
    st = review.load()["items"].get(str(trade_id)) or {}
    item["review"] = {
        "status": st.get("status", "yangi"),
        "status_label": I.t("statuses").get(st.get("status", "yangi"), ""),
        "commission_last": (st.get("commission") or [None])[-1],
    }
    item["disclaimer"] = I.t("disclaimer")
    item["sources"] = L.SOURCES_LIST
    item["lot_url"] = f"https://etender.uzex.uz/lot/{int(trade_id)}"
    return item


# ---------------------------------------------------------------- companies
def company(cid: str, mask: bool) -> dict | None:
    cid = cid.strip()
    Ls = lots()
    d = Ls.df
    P = protocols()
    b = P.bids
    node_ids: set[str] = set()
    stir = ""
    if cid.upper().startswith("YTT-"):
        real = Ls.alias_to_stir.get(cid)
        if real and not real.startswith("name:"):
            stir = real
        bm = b[b["alias"] == cid] if len(b) else b
        node_ids |= set(bm["node_id"]) if len(bm) else set()
        if not stir and len(bm):
            stir = next((s for s in bm["stir"] if s), "")
    elif cid.startswith("n-"):
        node_ids.add(cid)
    else:
        stir = clean_stir(cid)
    if stir:
        node_ids.add(stir)
        if len(b):
            node_ids |= set(b.loc[b["stir"] == stir, "node_id"])

    sup = d[d["winner_stir"] == stir] if stir else d.iloc[0:0]
    cus = d[d["customer_stir"] == stir] if stir else d.iloc[0:0]
    bids = b[b["node_id"].isin(node_ids)] if len(b) and node_ids else b.iloc[0:0] if len(b) else b
    if len(sup) == 0 and len(cus) == 0 and len(bids) == 0:
        return None

    if len(sup):
        name = sup["winner_name"].value_counts().index[0]
        person = bool(sup["winner_is_person"].iloc[0])
    elif len(cus):
        name = cus["customer_name"].value_counts().index[0]
        person = bool(cus["customer_is_person"].iloc[0])
    else:
        name = bids["bidder_name"].value_counts().index[0]
        person = bool(bids["is_person"].iloc[0])
    person = person or is_person(name, stir)
    disp_name, disp_stir = entity(name, stir, person, alias_for(stir or name) if person else "", mask)
    pt = P.trade_ids
    cols = present(d, LIST_COLS + ["customer_is_person", "customer_alias", "winner_is_person", "winner_alias"])

    def amt_sum(x: pd.DataFrame) -> float:
        return float(x.drop_duplicates(["trade_id", "contract_amount"])["_amount"].sum())

    out: dict[str, Any] = {
        "id": disp_stir or (cid if not (mask and person) else disp_name),
        "stir": disp_stir or None,
        "name": disp_name,
        "masked": bool(mask and person),
        "is_person": person,
        "roles": [x for x, ok in (("supplier", len(sup)), ("customer", len(cus)), ("bidder", len(bids))) if ok],
    }
    if len(sup):
        red = sup["risk_level"] == "qizil"
        custs = (
            sup.assign(red=red).groupby("customer_stir")
            .agg(name=("customer_name", "first"), wins=("deal_id", "size"), red=("red", "sum"),
                 amount=("_amount", "sum"), cp=("customer_is_person", "first"), ca=("customer_alias", "first"))
            .sort_values(["wins", "amount"], ascending=False).head(15).reset_index()
        )
        by_year = sup.assign(red=red).groupby("year").agg(wins=("deal_id", "size"), red=("red", "sum")).reset_index()
        hist = sup.sort_values("protocol_date", ascending=False).head(200)
        out["supplier"] = {
            "wins": int(len(sup)),
            "red_lots": int(red.sum()),
            "amount": amt_sum(sup),
            "red_amount": amt_sum(sup[red]),
            "avg_score": float(sup["risk_score"].mean()),
            "avg_price_drop": float(sup["price_drop"].mean()),
            "customers_served": int(sup["customer_stir"].nunique()),
            "first_date": sup["protocol_date"].min().strftime("%Y-%m-%d"),
            "last_date": sup["protocol_date"].max().strftime("%Y-%m-%d"),
            "top_customers": [
                {"customer_stir": entity(c.name, c.customer_stir, c.cp, c.ca, mask)[1],
                 "customer_name": entity(c.name, c.customer_stir, c.cp, c.ca, mask)[0],
                 "wins": int(c.wins), "red": int(c.red), "amount": float(c.amount)}
                for c in custs.itertuples(index=False)
            ],
            "by_year": [{k: clean(v) for k, v in x.items()} for x in by_year.to_dict("records")],
            "history": [lot_item(x, mask, int(x["trade_id"]) in pt) for x in hist[cols].to_dict("records")],
        }
    if len(cus):
        red = cus["risk_level"] == "qizil"
        sups = (
            cus[cus["winner_stir"] != ""].assign(red=red).groupby("winner_stir")
            .agg(name=("winner_name", "first"), wins=("deal_id", "size"), red=("red", "sum"),
                 amount=("_amount", "sum"), wp=("winner_is_person", "first"), wa=("winner_alias", "first"))
            .sort_values(["wins", "amount"], ascending=False).head(15).reset_index()
        )
        hist = cus.sort_values("protocol_date", ascending=False).head(200)
        out["customer"] = {
            "lots": int(len(cus)),
            "red_lots": int(red.sum()),
            "amount": amt_sum(cus),
            "red_amount": amt_sum(cus[red]),
            "suppliers": int(cus["winner_stir"].nunique()),
            "top_suppliers": [
                {"winner_stir": entity(s.name, s.winner_stir, s.wp, s.wa, mask)[1],
                 "winner_name": entity(s.name, s.winner_stir, s.wp, s.wa, mask)[0],
                 "wins": int(s.wins), "share": float(s.wins / len(cus)), "red": int(s.red), "amount": float(s.amount)}
                for s in sups.itertuples(index=False)
            ],
            "history": [lot_item(x, mask, int(x["trade_id"]) in pt) for x in hist[cols].to_dict("records")],
        }
    if len(bids):
        H = history()
        my = set(bids["node_id"])
        partners: Counter = Counter()
        for pair, c in H.cobid.items():
            if pair & my:
                other = next(iter(pair - my), None)
                if other:
                    partners[other] += c
        name_of = {}
        meta = b.drop_duplicates("node_id").set_index("node_id")
        for nid, _ in partners.most_common(15):
            if nid in meta.index:
                m = meta.loc[nid]
                nm, _s = entity(m["bidder_name"], m["stir"], bool(m["is_person"]), m["alias"], mask)
                name_of[nid] = (nm, (m["alias"] if (mask and m["is_person"]) else nid))
        out["bidder"] = {
            "protocols": int(bids["trade_id"].nunique()),
            "wins": int(sum(H.n_wins.get(n, 0) for n in my)),
            "second": int(sum(H.n_second.get(n, 0) for n in my)),
            "co_bidders": [
                {"node_id": name_of[n][1], "name": name_of[n][0], "count": int(c)}
                for n, c in partners.most_common(15) if n in name_of
            ],
            "trades": sorted(int(t) for t in bids["trade_id"].unique()),
        }
    out["disclaimer"] = I.t("disclaimer")
    return out


# ---------------------------------------------------------------- model v2 points table
# Mirrors ml/engine_v2.py VM653 (used only for indicators that never fired, so no signals_json row carries the ref).
VM653_FALLBACK = {
    "low_comp_no_drop": "VM-653, 2-ilova, №7", "single_bidder": "VM-653, 2-ilova, №7",
    "captive_customer": "VM-653, 2-ilova, №8", "repeat_pair": "VM-653, 2-ilova, №8",
    "commission_concentration": "VM-653, 2-ilova, №8", "registered_same_period": "VM-653, 2-ilova, №8",
    "new_firm_winner": "VM-653, 2-ilova, №8",
    "perennial_runner_up": "VM-653, 2-ilova, №9", "cover_pair": "VM-653, 2-ilova, №9",
    "decorative_bidder": "VM-653, 2-ilova, №9",
    "subjective_decides": "VM-653, 2-ilova, №5", "vat_anomaly": "VM-653, 2-ilova, №11",
    "same_address": "VM-653, 2-ilova, №21", "near_address": "VM-653, 2-ilova, №21",
    "fast_submissions": "VM-653, 2-ilova, №22 (bilvosita)", "customer_supplier_address": "VM-653, 2-ilova, №23",
    "handoff_repeat": "VM-653, 2-ilova, №25", "refusal_ring": "VM-653, 2-ilova, №25 va №9", "brand_in_spec": "VM-653, 2-ilova, №1",
    "info_leak": "VM-653, 2-nizom 6-band (ma'lumotni oshkor etish)",
    "winner_never_discounts": "VM-653, 2-nizom 17-d", "drop_below_expected": "VM-653, 2-nizom 17-d",
    "inn_history": "VM-653, 2-nizom 17-d",
}


def _model_doc_rows() -> dict[str, dict]:
    """docs/model_v2.md weights table (written by ml/engine_v2.py): source, fires, customers, weight, points."""
    from .store import ROOT

    f = ROOT / "docs" / "model_v2.md"
    if not f.exists():
        return {}
    out: dict[str, dict] = {}
    header_seen = False
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("| Signal |"):
            header_seen = True
            continue
        if not header_seen:
            continue
        if not line.startswith("|"):
            if out:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 8 or set(cells[0]) <= {"-"}:
            continue

        def num(x: str) -> float | None:
            x = x.replace(",", "").strip()
            try:
                return float(x)
            except ValueError:
                return None

        out[cells[0]] = {"route": cells[1], "source": cells[2], "fires": num(cells[3]), "customers": num(cells[4]),
                         "weight": num(cells[6]), "points": num(cells[7])}
    return out


def _signal_stats() -> dict[str, dict]:
    """Per indicator from lot_scores.signals_json: points, weight, route, VM-653 ref and how many lots fired it."""
    import json

    d = lots().df
    out: dict[str, dict] = {}
    if "signals_json" not in d.columns:
        return out
    for sj in d["signals_json"].dropna():
        try:
            items = json.loads(sj)
        except (TypeError, ValueError):
            continue
        for x in items:
            k = x.get("key")
            if not k:
                continue
            e = out.get(k)
            if e is None:
                e = out[k] = {"points": _points(x), "weight": float(x.get("weight", 0) or 0), "route": x.get("route", ""),
                              "vm653": x.get("vm653") or "", "observed_only": _observed(x), "fires": 0}
            e["fires"] += 1
    return out


def indicators_table() -> dict:
    """All model-v2 indicators with their fixed points (100 × weight / Σweights), route, VM-653 ref and source."""
    sig = cache.derived("signal_stats", ("lot_scores",), _signal_stats)
    doc = _model_doc_rows()  # ~5 KB markdown, parsed per call
    keys = list(doc) + [k for k in sig if k not in doc]
    P = I.POINTS[I.cur()]
    items = []
    for k in keys:
        dm, sm = doc.get(k, {}), sig.get(k, {})
        pts = sm.get("points") if sm else None
        if pts is None:
            pts = int(dm.get("points") or 0)
        route = sm.get("route") or dm.get("route") or ""
        items.append({
            "key": k,
            "label": ind_label(k),
            "points": int(pts),
            "weight": clean(sm.get("weight") if sm else dm.get("weight")),
            "observed_only": int(pts) == 0,
            "route": route,
            "route_label": P["route"].get(route, route),
            "vm653": sm.get("vm653") or VM653_FALLBACK.get(k, ""),
            "source": I.source_text(dm.get("source", "")) if dm else "",
            # docs/model_v2.md "Yonish soni" (engine's own count) when present, else lots carrying the signal
            "fires": int(dm["fires"]) if dm.get("fires") is not None else int(sm.get("fires", 0)),
        })
    items.sort(key=lambda x: (x["observed_only"], -x["points"], x["key"]))
    return {
        "items": items,
        "total_points": int(sum(x["points"] for x in items)),
        "rule": P["rule"],
        "score_label": P["score_label"],
        "score_hint": P["score_hint"],
        "observed_note": P["observed_note"],
        "source": "docs/model_v2.md + lot_scores" if doc else "lot_scores",
    }
