"""Refusal-chain groups (/api/groups): firms linked by repeated refuser -> taker lot hand-offs.

Same logic as ml/refusal_chains.py: directed refuser->taker pair counts from refusal_pairs.parquet; groups are
weakly connected components of the graph of pairs repeated at least twice (>= 2 members). Group ids (G1, G2, ...)
are ordered by the number of lots handed off inside the group. Amounts are the value of the handed-off lots
(the DealsList re-award row usually repeats the original amount, so this is NOT a price change).
These are risk signals for review, not findings of collusion.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import networkx as nx
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from . import i18n as I
from .masking import alias_for, is_person
from .service import clean
from .store import cache, clean_stir

router = APIRouter(prefix="/api/groups", tags=["groups"])
MIN_PAIR = 2


@dataclass
class Groups:
    items: list[dict] = field(default_factory=list)        # one per group, ordered
    by_id: dict = field(default_factory=dict)
    firm_group: dict = field(default_factory=dict)        # firm id -> group id
    names: dict = field(default_factory=dict)             # firm id -> display name
    pairs: pd.DataFrame | None = None


def _build() -> Groups:
    p = cache.table("refusal_pairs")
    out = Groups()
    if p is None or len(p) == 0:
        return out
    p = p.copy()
    p["refuser"] = p["refuser"].astype(str)
    p["taker"] = p["taker"].astype(str)
    for col, nm in (("refuser", "refuser_name"), ("taker", "taker_name")):
        for f, n in zip(p[col], p[nm]):
            out.names.setdefault(f, str(n or f))
    pair_n = p.groupby(["refuser", "taker"]).size()
    rep = nx.DiGraph([(a, b) for (a, b), w in pair_n.items() if w >= MIN_PAIR])
    comps = [c for c in nx.weakly_connected_components(rep) if len(c) >= 2]
    groups = []
    for members in comps:
        inside = p[p["refuser"].isin(members) & p["taker"].isin(members)]
        g = nx.DiGraph()
        g.add_nodes_from(members)
        for (a, b), w in inside.groupby(["refuser", "taker"]).size().items():
            g.add_edge(a, b, weight=int(w))
        recip = {tuple(sorted((a, b))) for a, b in g.edges if g.has_edge(b, a)}
        loops = [c for c in nx.simple_cycles(g, length_bound=4) if len(c) >= 3]
        lots = inside.drop_duplicates("trade_id")
        groups.append({
            "members": sorted(members), "graph": g, "lots_df": inside,
            "lots": int(lots["trade_id"].nunique()), "handoffs": int(len(inside)),
            "value": float(lots["taker_price"].fillna(0).sum()),
            "reciprocal": len(recip), "loops": len(loops), "recip_pairs": recip,
        })
    groups.sort(key=lambda x: (-x["lots"], -len(x["members"])))
    for i, gr in enumerate(groups, start=1):
        gr["id"] = f"G{i}"
        out.by_id[gr["id"]] = gr
        for m in gr["members"]:
            out.firm_group[m] = gr["id"]
    out.items = groups
    out.pairs = p
    return out


def groups() -> Groups:
    return cache.derived("refusal_groups", ("refusal_pairs",), _build)


def _person(firm: str, name: str) -> bool:
    stir = clean_stir(firm) if firm.isdigit() else ""
    return is_person(name, stir)


def _disp(firm: str, mask: bool) -> tuple[str, str]:
    """(display id, display name) for a firm, pseudonymised for individuals in mask mode."""
    name = groups().names.get(firm, firm)
    if mask and _person(firm, name):
        a = alias_for(firm or name)
        return a, a
    return firm, name


def _resolve_firm(firm: str) -> str | None:
    G = groups()
    f = firm.strip()
    for pre in ("s:", "c:", "s-", "c-"):
        if f.startswith(pre):
            f = f[len(pre):]
    if f in G.firm_group:
        return f
    if f.upper().startswith("YTT-"):
        for m in G.firm_group:
            if alias_for(m) == f or alias_for(G.names.get(m, m)) == f:
                return m
    return None


@router.get("")
def list_groups(limit: int = Query(50, ge=1, le=500), mask: int = Query(1, ge=0, le=1)):
    G = groups()
    rows = []
    for gr in G.items[:limit]:
        top = sorted(gr["members"], key=lambda m: -gr["graph"].degree(m, weight="weight"))[:3]
        rows.append({
            "id": gr["id"], "members": len(gr["members"]), "lots": gr["lots"], "handoffs": gr["handoffs"],
            "value": gr["value"], "reciprocal": gr["reciprocal"], "loops": gr["loops"],
            "top": [_disp(m, bool(mask))[1] for m in top],
        })
    total_lots = int(sum(g["lots"] for g in G.items))
    return {"groups": rows, "total": len(G.items), "lots": total_lots,
            "value": float(sum(g["value"] for g in G.items)), "disclaimer": I.t("disclaimer")}


@router.get("/by-firm/{firm}")
def group_of_firm(firm: str):
    f = _resolve_firm(firm)
    return {"group_id": groups().firm_group.get(f) if f else None}


@router.get("/{gid}")
def group_detail(gid: str, mask: int = Query(1, ge=0, le=1)):
    G = groups()
    gr = G.by_id.get(gid.upper())
    if gr is None:
        raise HTTPException(404, "Guruh topilmadi")
    m = bool(mask)
    g: nx.DiGraph = gr["graph"]
    out_n = Counter(gr["lots_df"]["refuser"])
    in_n = Counter(gr["lots_df"]["taker"])
    nodes = []
    for f in gr["members"]:
        did, name = _disp(f, m)
        nodes.append({"id": did, "name": name, "stir": did if f.isdigit() or did != f else None,
                      "refused": int(out_n.get(f, 0)), "taken": int(in_n.get(f, 0)),
                      "masked": did != f})
    edges = []
    for a, b, e in g.edges(data=True):
        edges.append({"source": _disp(a, m)[0], "target": _disp(b, m)[0], "weight": e["weight"],
                      "reciprocal": tuple(sorted((a, b))) in gr["recip_pairs"]})
    lots = []
    for r in gr["lots_df"].sort_values("taken_at").to_dict("records"):
        lots.append({
            "trade_id": int(r["trade_id"]), "lot_number": str(r.get("lot_number") or ""),
            "refuser": _disp(r["refuser"], m)[0], "refuser_name": _disp(r["refuser"], m)[1],
            "taker": _disp(r["taker"], m)[0], "taker_name": _disp(r["taker"], m)[1],
            "refused_at": clean(r["refused_at"]), "taken_at": clean(r["taken_at"]),
            "value": clean(r["taker_price"]),
        })
    return {
        "id": gr["id"], "nodes": nodes, "edges": edges, "lots": lots,
        "stats": {"members": len(nodes), "lots": gr["lots"], "handoffs": gr["handoffs"], "value": gr["value"],
                  "reciprocal": gr["reciprocal"], "loops": gr["loops"]},
        "disclaimer": I.t("disclaimer"),
    }
