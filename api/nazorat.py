"""Committee work queue (/nazorat) and the customer commission view (/komissiya).

Pre-contract lot = etender deal_status "Баённома шакллантирилган" (protocol formed, contract not signed).

Routing rule (non-negotiable):
- supplier–supplier signals (bid-level, from protocols) may be shown to the customer's commission;
- customer–supplier signals (all lot-level rules and the overall risk score, which includes them) go to the
  Committee only. The commission view therefore shows NO risk score or badge, only the supplier–supplier
  indicator, and a lot that is red only for customer–supplier reasons looks identical to any other lot.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from . import i18n as I
from . import labels as L
from . import review
from .service import LIST_COLS, bidders_table, checks_for, clean, entity, lot_item, present, reason_items, signals
from .pairs import pair_history
from .store import cache, lots, protocols
from .store import population_totals as totals

ROW_COLS = sorted(set(LIST_COLS + [
    "customer_is_person", "customer_alias", "winner_is_person", "winner_alias", "protocol_date", "route_ss", "route_cs",
]))

SS_FLAGS = ["perennial_runner_up", "filler_bidder", "loser_at_start", "fast_submissions", "cover_pair", "same_tech"]
SS_HINT_CODES = {"never_beat", "always_second", "never_won", "time_gap", "same_tech"}  # not "red_wins" (customer-level)


# ---------------------------------------------------------------- demo clock
def now() -> datetime:
    """'Now' for queue maths: env NOW (ISO) if set, else the latest protocol date in the data.

    Pinning keeps "today" and "overdue" stable while the demo snapshot is frozen.
    """
    env = os.environ.get("NOW")
    if env:
        try:
            return datetime.fromisoformat(env)
        except ValueError:
            pass
    d = lots().df
    return d["protocol_date"].max().to_pydatetime() if len(d) else datetime.now()


# ---------------------------------------------------------------- supplier–supplier indicator
def _build_ss() -> dict[int, list[str]]:
    """trade_id -> list of supplier–supplier flags (bid-level only).

    v2 model: route-"A" signals from lot_scores.signals_json. Fallback: protocol_lot_profiles + identical tech scores.
    """
    out: dict[int, list[str]] = {}
    prof = cache.table("protocol_lot_profiles")
    if prof is not None and len(prof):
        cols = [c for c in SS_FLAGS if c in prof.columns]
        for row in prof[["trade_id"] + cols].itertuples(index=False):
            vals = row._asdict()
            out[int(vals["trade_id"])] = [c for c in cols if bool(vals[c])]
    b = protocols().bids
    if len(b) and "tech_score" in b:
        tb = b[b["tech_score"].fillna(0) > 0]
        dup = tb.groupby("trade_id")["tech_score"].apply(lambda s: s.duplicated().any())
        for tid, has in dup.items():
            out.setdefault(int(tid), [])
            if has and "same_tech" not in out[int(tid)]:
                out[int(tid)].append("same_tech")
        for tid in protocols().trade_ids:
            out.setdefault(int(tid), [])
    d = lots().df
    if "signals_json" in d.columns:
        has = d["has_protocol"].fillna(False).astype(bool) if "has_protocol" in d.columns else d["signals_json"].notna()
        for tid, sj, hp in zip(d["trade_id"], d["signals_json"], has):
            keys = [x["key"] for x in signals({"signals_json": sj}) if x.get("route") == "A"]
            if hp or keys:
                # v2 keys are authoritative; keep only the identical-tech flag computed from the bids.
                prev = out.get(int(tid), [])
                out[int(tid)] = list(dict.fromkeys(keys + [k for k in prev if k == "same_tech"]))
    return out


def _build_supplier_scores() -> dict[int, int]:
    d = lots().df
    if "score_supplier" not in d.columns:
        return {}
    g = d.groupby("trade_id")["score_supplier"].max()
    return {int(k): int(v) for k, v in g.items() if pd.notna(v)}


def supplier_scores() -> dict[int, int]:
    return cache.derived("supplier_scores", ("lot_scores",), _build_supplier_scores)


def ss_flags() -> dict[int, list[str]]:
    return cache.derived("ss_flags", ("protocol_lot_profiles", "protocol_bids", "protocol_lots", "lot_scores"), _build_ss)


def ss_indicator(trade_id: int) -> dict:
    flags = ss_flags().get(int(trade_id))
    labels = I.t("ss_flags")
    lv = I.t("ss_level")
    if flags is None:
        return {"available": False, "level": "noprot", "label": lv["noprot"], "count": 0, "total": len(SS_FLAGS), "flags": []}
    n = len(flags)
    score = supplier_scores().get(int(trade_id))
    if score is not None:
        # v2: supplier–supplier evidence score (bid-level only); never the overall risk score.
        level = "strong" if score >= 50 else ("some" if (score > 0 or n > 0) else "none")
    else:
        level = "strong" if n >= 2 else ("some" if n == 1 else "none")
    return {
        "available": True, "level": level, "label": lv[level], "count": n, "total": max(len(SS_FLAGS), n),
        "score": score, "flags": [{"key": f, "label": labels.get(f, f)} for f in flags],
    }


# ---------------------------------------------------------------- pre-contract frame
def _routing_cs(d: pd.DataFrame) -> np.ndarray:
    m = np.zeros(len(d), dtype=bool)
    if "signals_json" in d.columns:
        m |= np.array([any(x.get("route") == "B" for x in signals({"signals_json": sj})) for sj in d["signals_json"]], dtype=bool)
    for k in L.ROUTING["customer_supplier"]["rules"]:
        if f"r_{k}" in d:
            m |= d[f"r_{k}"].to_numpy().astype(bool)
    for feat, thr in L.ROUTING["customer_supplier"].get("features", {}).items():
        if feat in d:
            m |= (d[feat].fillna(0).to_numpy() >= thr)
    return m


def _build_pre() -> pd.DataFrame:
    e = cache.table("etender_deals")
    d = lots().df
    if e is None:
        return d.iloc[0:0].assign(route_ss=False, route_cs=False)
    ids = set(e.loc[e["deal_status"] == L.PRE_CONTRACT_STATUS, "deal_id"].tolist())
    p = d[d["deal_id"].isin(ids)].copy()
    ssf = ss_flags()
    p["route_ss"] = [bool(ssf.get(int(t))) for t in p["trade_id"]]
    p["route_cs"] = _routing_cs(p)
    return p


def pre_contract() -> pd.DataFrame:
    return cache.derived("pre_contract", ("etender_deals", "lot_scores", "protocol_lot_profiles", "protocol_bids"), _build_pre)


def unscored_pre_contract() -> int:
    e = cache.table("etender_deals")
    if e is None:
        return 0
    n = int((e["deal_status"] == L.PRE_CONTRACT_STATUS).sum())
    return max(0, n - len(pre_contract()))


def routing_list(ss: bool, cs: bool) -> list[dict]:
    R = I.t("routing")
    out = []
    if ss:
        out.append({"key": "supplier_supplier", "label": R["supplier_supplier"][0], "note": R["supplier_supplier"][1]})
    if cs:
        out.append({"key": "customer_supplier", "label": R["customer_supplier"][0], "note": R["customer_supplier"][1]})
    return out


def _review_view(st: dict | None) -> dict:
    st = st or {}
    status = st.get("status", "yangi")
    return {
        "status": status,
        "status_label": I.t("statuses").get(status, status),
        "assignee": st.get("assignee"),
        "urgent": bool(st.get("urgent", False)),
        "comment": st.get("comment", ""),
        "updated_at": st.get("updated_at"),
        "updated_by": st.get("updated_by"),
        "commission": [review.commission_view(c) for c in st.get("commission", [])],
    }


def _chart(t_now: datetime, capacity: int) -> list[dict]:
    d = lots().df
    start = (t_now - timedelta(days=13)).replace(hour=0, minute=0, second=0, microsecond=0)
    w = d[d["protocol_date"] >= start]
    day = w["protocol_date"].dt.strftime("%Y-%m-%d")
    red = (w["risk_level"] == "qizil").groupby(day).sum()
    tot = day.value_counts()
    out = []
    for i in range(14):
        k = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        out.append({"date": k, "red": int(red.get(k, 0)), "total": int(tot.get(k, 0)), "capacity": capacity})
    return out


# ---------------------------------------------------------------- Committee queue
def queue(window_days: int | None, level: str | None, status: str | None, limit: int, offset: int, mask: bool) -> dict:
    t_now = now()
    state = review.load()
    s = state["settings"]
    capacity = int(s["staff"]) * int(s["per_day"])
    sla = int(s["sla_hours"])
    P = pre_contract()
    items_state = state["items"]
    # lots the customer's commission referred to the Committee ("Raqobat qo'mitasiga murojaat")
    referred: dict[int, str] = {}
    for k, v in items_state.items():
        refs = [c.get("ts", "") for c in (v or {}).get("commission", []) if c.get("action") == "refer"]
        if refs:
            referred[int(k)] = max(refs)
    in_window = P["protocol_date"] >= t_now - timedelta(days=window_days) if window_days else pd.Series(True, index=P.index)
    # referred lots always enter the queue, whatever the date window
    W = P[in_window | P["trade_id"].isin(list(referred))]

    def st_of(t) -> str:
        return (items_state.get(str(int(t))) or {}).get("status", "yangi")

    from .pu import pu_map

    pu = pu_map()
    st_series = W["trade_id"].map(st_of)
    hours = ((t_now - W["protocol_date"]).dt.total_seconds() / 3600.0).clip(lower=0)
    red = (W["risk_level"] == "qizil").to_numpy()
    # AI pattern: PU top decile and NOT red (red lots are already first in the queue)
    ai = np.array([bool(pu.get(int(t), {}).get("top")) for t in W["trade_id"]]) & ~red
    pu_score = np.array([pu.get(int(t), {}).get("score", 0.0) for t in W["trade_id"]])
    is_open = st_series.isin(L.REVIEW_OPEN).to_numpy()
    ref_ts = W["trade_id"].map(lambda t: referred.get(int(t), "")).to_numpy()
    from_kom = (ref_ts != "") & is_open  # stays on top until the Committee closes it
    flagged = red | ai | from_kom

    grp = np.where(from_kom, -1, np.where(red, 0, np.where(ai, 1, 2)))
    ref_key = np.array([pd.Timestamp(x).value / 1e15 if x else 0.0 for x in ref_ts])  # newest referral first
    key = np.where(grp == -1, ref_key, np.where(grp == 1, pu_score * 100, W["risk_score"].to_numpy()))
    order = W.assign(_red=red.astype(int), _ai=ai, _kom=from_kom, _ref=ref_ts, _grp=grp, _k=key, _h=hours).sort_values(
        ["_grp", "_k", "_h"], ascending=[True, False, False], kind="stable")
    # capacity applies to the combined list (red + AI pattern)
    open_red_ids = order.loc[(order["_grp"] < 2) & order["trade_id"].map(st_of).isin(L.REVIEW_OPEN), "deal_id"].tolist()
    today_ids = set(open_red_ids[:capacity])
    waiting_ids = set(open_red_ids[capacity:])
    overdue_mask = flagged & is_open & (hours.to_numpy() > sla)

    allst = P["trade_id"].map(st_of)
    amt = P["contract_amount"].fillna(0.0)
    reviewed = ~allst.isin(L.REVIEW_OPEN)
    stopped = allst.isin(L.REVIEW_STOP)

    kpis = {
        "awaiting": int(len(W)),
        "red": int(red.sum()),
        "ai": int(ai.sum()),
        "from_commission": int(from_kom.sum()),
        "open_red": len(open_red_ids),
        "queue_today": len(today_ids),
        "waiting": len(waiting_ids),
        "capacity": capacity,
        "overdue": int(overdue_mask.sum()),
        "reviewed_count": int(reviewed.sum()),
        "reviewed_amount": float(amt[reviewed].sum()),
        "stopped_count": int(stopped.sum()),
        "stopped_amount": float(amt[stopped].sum()),
        "pre_contract_total": int(len(P)),
        "unscored": unscored_pre_contract(),
        "new_today": int((W["protocol_date"] >= t_now.replace(hour=0, minute=0, second=0, microsecond=0)).sum()),
    }
    tot = totals()
    kpis["totals_source"] = "computed"
    if tot:
        # Snapshot = all red + a green sample: the all-time pre-contract counts come from totals.json.
        kpis["pre_contract_total"] = int(tot.get("pre_contract_total", kpis["pre_contract_total"]))
        kpis["pre_contract_red"] = int(tot.get("pre_contract_red", kpis["red"]))
        if not window_days:
            kpis["awaiting"] = kpis["pre_contract_total"]
            kpis["red"] = kpis["pre_contract_red"]
        kpis["totals_source"] = "totals.json"
        kpis["sample"] = True

    view = order
    if level in ("qizil", "yashil"):
        view = view[view["risk_level"] == level]
    elif level == "flagged":
        view = view[view["_grp"] < 2]
    elif level == "ai":
        view = view[view["_ai"]]
    elif level == "commission":
        view = view[view["_kom"]]
    if status == "open":
        view = view[view["trade_id"].map(st_of).isin(L.REVIEW_OPEN)]
    elif status in L.REVIEW_STATUSES:
        view = view[view["trade_id"].map(st_of) == status]
    total = len(view)
    page = view.iloc[offset: offset + limit]
    rows = []
    for r in page[present(page, ROW_COLS) + ["_h", "_ai", "_kom", "_ref"]].to_dict("records"):
        it = lot_item(r, mask)
        pu_row = pu.get(int(r["trade_id"])) or {}
        if not it.get("top_reason") and pu_row.get("reasons"):
            # AI-tagged lot without a lot-level reason: show the AI pattern reason instead of an empty cell
            it["top_reason"] = pu_row["reasons"][0]
            it["top_reason_source"] = "pu"
        h = float(r["_h"])
        rv = _review_view(items_state.get(str(int(r["trade_id"]))))
        it.update({
            "hours_since": round(h, 1),
            "routing": routing_list(bool(r["route_ss"]), bool(r["route_cs"])),
            "review": rv,
            "slot": "today" if r["deal_id"] in today_ids else ("waiting" if r["deal_id"] in waiting_ids else None),
            "overdue": bool((r["risk_level"] == "qizil" or r["_ai"] or r["_kom"]) and rv["status"] in L.REVIEW_OPEN and h > sla),
            "ai_tag": bool(r["_ai"]),
            "from_commission": bool(r["_kom"]),
            "referred_at": r["_ref"] or None,
            "pu_top_pct": (pu.get(int(r["trade_id"])) or {}).get("top_pct"),
        })
        rows.append(it)
    audit = [review.audit_view(e) for e in reversed(state["audit"][-40:])]
    return {
        "now": t_now.strftime("%Y-%m-%dT%H:%M:%S"),
        "window_days": window_days,
        "settings": s,
        "statuses": [{"key": k, "label": v} for k, v in I.t("statuses").items()],
        "kpis": kpis,
        "chart": _chart(t_now, capacity),
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
        "audit": audit,
        "disclaimer": I.t("disclaimer"),
        "state_path": str(review.state_path()),
    }


# ---------------------------------------------------------------- customer commission view
def commission_customers(mask: bool) -> list[dict]:
    P = pre_contract()
    if len(P) == 0:
        return []
    g = P.groupby("customer_stir").agg(
        name=("customer_name", "first"), lots=("deal_id", "size"), ss=("route_ss", "sum"),
        cp=("customer_is_person", "first"), ca=("customer_alias", "first"), last=("protocol_date", "max"))
    # Order by supplier–supplier signals only (never by the overall score, which includes customer–supplier rules).
    g = g.sort_values(["ss", "lots", "last"], ascending=False).reset_index()
    out = []
    for r in g.itertuples(index=False):
        n, s = entity(r.name, r.customer_stir, r.cp, r.ca, mask)
        out.append({"customer_stir": s, "customer_name": n, "lots": int(r.lots), "ss_lots": int(r.ss)})
    return out


def _commission_lot(r: dict, mask: bool) -> dict:
    """Lot fields safe for the commission: no score, level or lot-level reasons."""
    it = lot_item(r, mask)
    for k in ("risk_score", "risk_level", "top_reason"):
        it.pop(k, None)
    return it


def commission_lots(customer_stir: str, mask: bool) -> list[dict]:
    P = pre_contract()
    cs = customer_stir
    if cs.upper().startswith("YTT-"):
        cs = lots().alias_to_stir.get(cs, cs)
    sub = P[P["customer_stir"] == cs].copy()
    sub["_ssn"] = [len(ss_flags().get(int(t), [])) for t in sub["trade_id"]]
    sub = sub.sort_values(["_ssn", "protocol_date"], ascending=False)
    out = []
    for r in sub[present(sub, ROW_COLS)].to_dict("records"):
        it = _commission_lot(r, mask)
        it["ss"] = ss_indicator(int(r["trade_id"]))
        out.append(it)
    return out


def _ss_recommendation(ind: dict) -> dict:
    R = I.t("rec")
    key = {"strong": "ss_strong", "some": "ss_some", "none": "ss_none", "noprot": "ss_noprot"}[ind["level"]]
    primary = "refer" if ind["level"] == "strong" else ("explain" if ind["level"] == "some" else None)
    return {"case": key, "text": R[key], "notes": [], "primary_action": primary}


def commission_report(trade_id: int, deal_id: int | None, mask: bool) -> dict | None:
    P = pre_contract()
    rows = P[P["trade_id"] == trade_id]
    if len(rows) == 0:
        rows = P[P["lot_number"] == str(trade_id)]
    if len(rows) == 0:
        return None
    trade_id = int(rows["trade_id"].iloc[0])
    row = rows[rows["deal_id"] == deal_id].iloc[0] if deal_id is not None and (rows["deal_id"] == deal_id).any() \
        else rows.iloc[0]
    r = row.to_dict()
    it = _commission_lot(r, mask)
    ind = ss_indicator(trade_id)
    # legal anchor (VM-653) for each supplier–supplier flag, from route-A signals only
    sig_a = {x.get("key"): x for x in signals(r) if x.get("route") == "A"}
    for f in ind["flags"]:
        x = sig_a.get(f["key"], {})
        f["vm653"] = x.get("vm653") or ""
        if f["label"] == f["key"] and x.get("text"):  # unknown key: fall back to the model's (Uzbek) sentence
            f["label"] = x["text"]
    prot = bidders_table(trade_id, r, mask)
    for b in prot.get("bidders", []):
        keep = [i for i, c in enumerate(b.get("hint_codes", [])) if c in SS_HINT_CODES]
        b["hints"] = [b["hints"][i] for i in keep]
        b["hint_codes"] = [b["hint_codes"][i] for i in keep]
        b["has_signal"] = bool(b["hints"])
    st = review.load()["items"].get(str(trade_id)) or {}
    it.update({
        "ss": ind,
        # supplier–supplier (route A) check steps only; route B checks never reach the commission
        "checks": checks_for(r, route="A"),
        # points table rows: supplier–supplier (route A) indicators only, never route B or the overall score
        "reason_items": reason_items(r, route="A"),
        "pair": pair_history(trade_id, audience="commission"),
        "protocol": prot,
        "recommendation": _ss_recommendation(ind),
        "commission_actions": [review.commission_view(c) for c in st.get("commission", [])],
        "disclaimer": I.t("disclaimer"),
        "sources": L.SOURCES_LIST,
        "lot_url": f"https://etender.uzex.uz/lot/{trade_id}",
    })
    return it
