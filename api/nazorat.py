"""Committee work queue (/nazorat) and the customer commission view (/komissiya).

Pre-contract lot = etender deal_status "Баённома шакллантирилган" (protocol formed, contract not signed).
"""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from . import labels as L
from . import review
from .service import bidders_table, clean, entity, lot_item, split_reasons
from .store import cache, lots

ROW_COLS = [
    "deal_id", "trade_id", "lot_number", "date_str", "title", "customer_name", "customer_stir", "winner_name",
    "winner_stir", "start_amount", "contract_amount", "n_participants", "price_drop", "risk_score", "risk_level",
    "reasons", "customer_is_person", "customer_alias", "winner_is_person", "winner_alias", "protocol_date",
    "route_ss", "route_cs",
]


def _routing_flags(d: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    def any_rule(keys):
        m = np.zeros(len(d), dtype=bool)
        for k in keys:
            if f"r_{k}" in d:
                m |= d[f"r_{k}"].to_numpy().astype(bool)
        return m

    ss = any_rule(L.ROUTING["supplier_supplier"]["rules"])
    cs = any_rule(L.ROUTING["customer_supplier"]["rules"])
    for feat, thr in L.ROUTING["customer_supplier"].get("features", {}).items():
        if feat in d:
            cs |= (d[feat].fillna(0).to_numpy() >= thr)
    return ss, cs


def _build_pre() -> pd.DataFrame:
    e = cache.table("etender_deals")
    d = lots().df
    if e is None:
        return d.iloc[0:0].assign(route_ss=False, route_cs=False)
    ids = set(e.loc[e["deal_status"] == L.PRE_CONTRACT_STATUS, "deal_id"].tolist())
    p = d[d["deal_id"].isin(ids)].copy()
    ss, cs = _routing_flags(p)
    p["route_ss"], p["route_cs"] = ss, cs
    return p


def pre_contract() -> pd.DataFrame:
    return cache.derived("pre_contract", ("etender_deals", "lot_scores"), _build_pre)


def unscored_pre_contract() -> int:
    e = cache.table("etender_deals")
    if e is None:
        return 0
    n = int((e["deal_status"] == L.PRE_CONTRACT_STATUS).sum())
    return n - len(pre_contract())


def routing_list(ss: bool, cs: bool, include_cs: bool = True) -> list[dict]:
    out = []
    if ss:
        r = L.ROUTING["supplier_supplier"]
        out.append({"key": "supplier_supplier", "label": r["label"], "note": r["note"]})
    if cs and include_cs:
        r = L.ROUTING["customer_supplier"]
        out.append({"key": "customer_supplier", "label": r["label"], "note": r["note"]})
    return out


def _review_view(st: dict | None) -> dict:
    st = st or {}
    status = st.get("status", "yangi")
    return {
        "status": status,
        "status_label": L.REVIEW_STATUSES.get(status, status),
        "assignee": st.get("assignee"),
        "urgent": bool(st.get("urgent", False)),
        "comment": st.get("comment", ""),
        "updated_at": st.get("updated_at"),
        "updated_by": st.get("updated_by"),
        "commission": st.get("commission", []),
    }


def _chart(now: datetime, capacity: int) -> list[dict]:
    d = lots().df
    start = (now - timedelta(days=13)).replace(hour=0, minute=0, second=0, microsecond=0)
    w = d[d["protocol_date"] >= start]
    day = w["protocol_date"].dt.strftime("%Y-%m-%d")
    red = (w["risk_level"] == "qizil").groupby(day).sum()
    tot = day.value_counts()
    out = []
    for i in range(14):
        k = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        out.append({"date": k, "red": int(red.get(k, 0)), "total": int(tot.get(k, 0)), "capacity": capacity})
    return out


def queue(window_days: int | None, level: str | None, status: str | None, limit: int, offset: int, mask: bool) -> dict:
    now = datetime.now()
    state = review.load()
    s = state["settings"]
    capacity = int(s["staff"]) * int(s["per_day"])
    sla = int(s["sla_hours"])
    P = pre_contract()
    W = P if not window_days else P[P["protocol_date"] >= now - timedelta(days=window_days)]
    items_state = state["items"]
    st_series = W["trade_id"].map(lambda t: (items_state.get(str(int(t))) or {}).get("status", "yangi"))
    hours = (now - W["protocol_date"]).dt.total_seconds() / 3600.0
    red = (W["risk_level"] == "qizil").to_numpy()
    is_open = st_series.isin(L.REVIEW_OPEN).to_numpy()

    order = W.assign(_red=red.astype(int), _h=hours).sort_values(
        ["_red", "risk_score", "_h"], ascending=[False, False, False], kind="stable")
    open_red_ids = order.loc[(order["_red"] == 1) & order["trade_id"].map(
        lambda t: (items_state.get(str(int(t))) or {}).get("status", "yangi") in L.REVIEW_OPEN), "deal_id"].tolist()
    today_ids = set(open_red_ids[:capacity])
    waiting_ids = set(open_red_ids[capacity:])
    overdue_mask = red & is_open & (hours.to_numpy() > sla)

    # value reviewed / stopped before contract (all pre-contract lots, any date)
    allst = P["trade_id"].map(lambda t: (items_state.get(str(int(t))) or {}).get("status", "yangi"))
    amt = P["contract_amount"].fillna(0.0)
    reviewed = ~allst.isin(L.REVIEW_OPEN)
    stopped = allst.isin(L.REVIEW_STOP)

    kpis = {
        "awaiting": int(len(W)),
        "red": int(red.sum()),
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
        "new_today": int((W["protocol_date"] >= now.replace(hour=0, minute=0, second=0, microsecond=0)).sum()),
    }

    view = order
    if level in ("qizil", "yashil"):
        view = view[view["risk_level"] == level]
    if status == "open":
        view = view[view["trade_id"].map(lambda t: (items_state.get(str(int(t))) or {}).get("status", "yangi") in L.REVIEW_OPEN)]
    elif status in L.REVIEW_STATUSES:
        view = view[view["trade_id"].map(lambda t: (items_state.get(str(int(t))) or {}).get("status", "yangi") == status)]
    total = len(view)
    page = view.iloc[offset: offset + limit]
    rows = []
    for r in page[ROW_COLS + ["_h"]].to_dict("records"):
        it = lot_item(r, mask)
        h = float(r["_h"])
        st = items_state.get(str(int(r["trade_id"])))
        rv = _review_view(st)
        it.update({
            "hours_since": round(h, 1),
            "routing": routing_list(bool(r["route_ss"]), bool(r["route_cs"])),
            "review": rv,
            "slot": "today" if r["deal_id"] in today_ids else ("waiting" if r["deal_id"] in waiting_ids else None),
            "overdue": bool(r["risk_level"] == "qizil" and rv["status"] in L.REVIEW_OPEN and h > sla),
        })
        rows.append(it)
    audit = list(reversed(state["audit"][-40:]))
    return {
        "now": now.strftime("%Y-%m-%dT%H:%M:%S"),
        "window_days": window_days,
        "settings": s,
        "statuses": [{"key": k, "label": v} for k, v in L.REVIEW_STATUSES.items()],
        "kpis": kpis,
        "chart": _chart(now, capacity),
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": rows,
        "audit": audit,
        "disclaimer": L.DISCLAIMER,
        "state_path": str(review.state_path()),
    }


# ---------------------------------------------------------------- customer commission view
CS_RULES = set(L.ROUTING["customer_supplier"]["rules"])
SS_RULES = set(L.ROUTING["supplier_supplier"]["rules"])
CS_HINT_PREFIXES = ("G'olib sifatida",)  # winner's red-lot history mixes customer-level signals -> hide


def commission_customers(mask: bool) -> list[dict]:
    P = pre_contract()
    if len(P) == 0:
        return []
    g = P.assign(red=(P["risk_level"] == "qizil")).groupby("customer_stir").agg(
        name=("customer_name", "first"), lots=("deal_id", "size"), red=("red", "sum"),
        cp=("customer_is_person", "first"), ca=("customer_alias", "first"), last=("protocol_date", "max"))
    g = g.sort_values(["red", "lots", "last"], ascending=False).reset_index()
    out = []
    for r in g.itertuples(index=False):
        n, s = entity(r.name, r.customer_stir, r.cp, r.ca, mask)
        out.append({"customer_stir": s, "customer_name": n, "lots": int(r.lots), "red": int(r.red)})
    return out


def commission_lots(customer_stir: str, mask: bool) -> list[dict]:
    P = pre_contract()
    cs = customer_stir
    if cs.upper().startswith("YTT-"):
        cs = lots().alias_to_stir.get(cs, cs)
    sub = P[P["customer_stir"] == cs].sort_values(["risk_score", "protocol_date"], ascending=False)
    out = []
    for r in sub[ROW_COLS].to_dict("records"):
        it = lot_item(r, mask)
        ss_only_red = r["risk_level"] == "qizil" and not r["route_ss"]
        it["top_reason"] = ""  # reasons are filtered per lot in the report view
        it["committee_review"] = bool(ss_only_red)
        out.append(it)
    return out


def _reason_is_cs(text: str) -> bool:
    t = text.lower()
    return ("buyurtmachi" in t) or ("bundan oldin" in t and "marta yutgan" in t)


def commission_report(trade_id: int, deal_id: int | None, mask: bool) -> dict | None:
    P = pre_contract()
    rows = P[P["trade_id"] == trade_id]
    if len(rows) == 0:
        return None
    row = rows[rows["deal_id"] == deal_id].iloc[0] if deal_id is not None and (rows["deal_id"] == deal_id).any() \
        else rows.sort_values("risk_score", ascending=False).iloc[0]
    r = row.to_dict()
    it = lot_item(r, mask)
    red = r["risk_level"] == "qizil"
    ss, cs = bool(r["route_ss"]), bool(r["route_cs"])
    reasons = [x for x in split_reasons(r.get("reasons", "")) if not _reason_is_cs(x)]
    rules = [
        {"key": k, "label": L.RULES[k]["label"], "description": L.RULES[k]["description"], "active": bool(r.get(f"r_{k}", 0))}
        for k in L.RULES if k in SS_RULES or k in ("single_bidder", "drop_below_expected")
    ]
    prot = bidders_table(int(trade_id), r, mask)
    # Visibility rule: drop customer-level history from bidder hints in the commission view.
    for b in prot.get("bidders", []):
        b["hints"] = [h for h in b["hints"] if not h.startswith(CS_HINT_PREFIXES)]
        b["has_signal"] = bool(b["hints"])
    has_ss_signal = ss or any(b["has_signal"] for b in prot.get("bidders", []))
    committee_only = red and not has_ss_signal
    if committee_only:
        mode = "committee_review"
        rec = {"text": "Qo'shimcha tekshiruv Raqobat qo'mitasi tomonidan o'tkazilmoqda.", "notes": []}
        reasons, rules = [], []
        for b in prot.get("bidders", []):
            b["hints"], b["has_signal"] = [], False
    elif red or has_ss_signal:
        mode = "signals"
        bidders = prot.get("bidders", [])
        others = [b for b in bidders if not b["is_winner"] and b["qualified"] is not False]
        clean_alt = [b for b in others if not b["has_signal"]]
        if bidders and (not others or not clean_alt):
            rec = {"text": L.REC_RED_NO_COMP, "notes": [L.CLOSING]}
        elif bidders and clean_alt:
            alt = sorted(clean_alt, key=lambda b: b["rank"] if b["rank"] is not None else 99)[0]
            diff = alt["price_diff"]
            rec = {"text": L.REC_RED_ALT.format(rank=int(alt["rank"]) if alt["rank"] is not None else "?", name=alt["name"],
                                                diff=(f"{diff:+.1%}".replace(".", ",") if diff is not None else "noma'lum")),
                   "notes": [L.REC_RED_ALT_NOTE, L.CLOSING]}
        else:
            rec = {"text": L.REC_RED, "notes": [L.CLOSING]}
    else:
        mode = "green"
        rec = {"text": L.REC_GREEN, "notes": []}
    st = review.load()["items"].get(str(int(trade_id))) or {}
    it.update({
        "mode": mode,
        "reasons": reasons[:3],
        "rules": rules,
        "protocol": prot,
        "recommendation": rec,
        "routing": routing_list(ss, cs, include_cs=False),
        "commission_actions": st.get("commission", []),
        "disclaimer": L.DISCLAIMER,
        "sources": L.SOURCES_LIST,
        "lot_url": f"https://etender.uzex.uz/lot/{int(trade_id)}",
    })
    # Never leak a customer–supplier sentence through the summary field either.
    it["top_reason"] = reasons[0] if reasons else ""
    return it
