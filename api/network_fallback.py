"""Fallback /api/network router (same contract as api/network.py, which supersedes it when present).

Built from data we already have:
- supplier–customer "contract" edges (pairs with at least one red lot, or >= MIN_PAIR_LOTS lots together)
- supplier–supplier "cobid" edges from protocol bids
Node types here: supplier, customer (category/region come with the graph-analyst's module).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import networkx as nx
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from . import i18n as I
from . import labels as L  # noqa: F401
from .masking import alias_for, is_person
from .service import clean, split_reasons
from .store import RULE_KEYS, cache, lots, protocols

router = APIRouter(prefix="/api/network", tags=["network"])
MIN_PAIR_LOTS = 5
MAX_NODES = 1000


@dataclass
class Net:
    G: nx.Graph
    meta: dict = field(default_factory=dict)        # node id -> attrs
    n_clusters: int = 0


def _sid(kind: str, stir: str) -> str:
    return f"{kind[0]}-{stir}"


def _build() -> Net:
    d = lots().df
    d = d[(d["winner_stir"] != "") & (d["customer_stir"] != "")]
    red = d["risk_level"] == "qizil"
    pairs = (
        d.assign(red=red).groupby(["winner_stir", "customer_stir"])
        .agg(weight=("deal_id", "size"), red=("red", "sum"), amount=("_amount", "sum"))
        .reset_index()
    )
    pairs = pairs[(pairs["red"] > 0) | (pairs["weight"] >= MIN_PAIR_LOTS)]
    G = nx.Graph()
    sup_ids = set(pairs["winner_stir"])
    cus_ids = set(pairs["customer_stir"])

    def node_stats(col: str, ids: set) -> pd.DataFrame:
        sub = d[d[col].isin(ids)]
        return sub.assign(red=(sub["risk_level"] == "qizil")).groupby(col).agg(
            lots=("deal_id", "size"), amount=("_amount", "sum"), red_lots=("red", "sum"),
            risk_score=("risk_score", "max"),
            name=("winner_name" if col == "winner_stir" else "customer_name", "first"),
        )

    for kind, col, ids in (("supplier", "winner_stir", sup_ids), ("customer", "customer_stir", cus_ids)):
        st = node_stats(col, ids)
        for stir, r in st.to_dict("index").items():
            nid = _sid(kind, stir)
            G.add_node(nid, type=kind, label=r["name"], stir=stir, lots=int(r["lots"]), amount=float(r["amount"]),
                       red_lots=int(r["red_lots"]), risk_score=int(r["risk_score"]),
                       person=is_person(r["name"], stir))
    for ws, cs, w, rd in zip(pairs["winner_stir"], pairs["customer_stir"], pairs["weight"], pairs["red"]):
        G.add_edge(_sid("supplier", ws), _sid("customer", cs), type="contract", weight=int(w), red=int(rd))

    # co-bidding edges from protocols
    b = protocols().bids
    if len(b):
        u = b.drop_duplicates(["trade_id", "node_id"])
        by_trade: dict = {}
        for tid, node_id, stir, name, person in zip(u["trade_id"], u["node_id"], u["stir"], u["bidder_name"], u["is_person"]):
            nid = _sid("supplier", stir) if stir else node_id
            if nid not in G:
                G.add_node(nid, type="supplier", label=name, stir=stir or "", lots=0, amount=0.0,
                           red_lots=0, risk_score=0, person=bool(person))
            by_trade.setdefault(tid, []).append(nid)
        for nodes in by_trade.values():
            for i, a in enumerate(nodes):
                for c in nodes[i + 1:]:
                    if G.has_edge(a, c) and G[a][c]["type"] == "cobid":
                        G[a][c]["weight"] += 1
                    elif not G.has_edge(a, c):
                        G.add_edge(a, c, type="cobid", weight=1, red=0)

    if G.number_of_nodes() == 0:
        return Net(G)
    pr = nx.pagerank(G, weight="weight")
    k = min(100, G.number_of_nodes())
    bc = nx.betweenness_centrality(G, k=k, seed=42, normalized=True)
    parts = sorted(nx.community.louvain_communities(G, weight="weight", seed=42), key=len, reverse=True)
    for i, p in enumerate(parts):
        for n in p:
            G.nodes[n]["cluster"] = i
    for n in G.nodes:
        a = G.nodes[n]
        a["pagerank"] = float(pr.get(n, 0.0))
        a["betweenness"] = float(bc.get(n, 0.0))
        a["risk_level"] = "qizil" if a["red_lots"] > 0 else "yashil"
    return Net(G, n_clusters=len(parts))


def net() -> Net:
    return cache.derived("network_fallback", ("lot_scores", "protocol_bids", "protocol_lots"), _build)


# ---------------------------------------------------------------- id masking
def _out_id(n: str, a: dict, mask: bool) -> str:
    if mask and a.get("person"):
        return f"{n[:2]}{alias_for(a.get('stir') or a.get('label'))}"
    return n


def _resolve(G: nx.Graph, nid: str) -> str | None:
    if nid in G:
        return nid
    if "YTT-" in nid:
        for n, a in G.nodes(data=True):
            if a.get("person") and _out_id(n, a, True) == nid:
                return n
    # bare STIR / alias given (e.g. from the company page)
    for kind in ("s-", "c-"):
        if f"{kind}{nid}" in G:
            return f"{kind}{nid}"
    return None


def _node_out(n: str, a: dict, mask: bool) -> dict:
    masked = mask and a.get("person")
    return {
        "id": _out_id(n, a, mask),
        "type": a["type"],
        "label": alias_for(a.get("stir") or a.get("label")) if masked else a["label"],
        "stir": (alias_for(a.get("stir") or a.get("label")) if masked else a.get("stir")) or None,
        "risk_score": a["risk_score"],
        "risk_level": a["risk_level"],
        "cluster": a.get("cluster", 0),
        "size": a["lots"],
        "lots": a["lots"],
        "contract_amount": a["amount"],
        "red_lots": a["red_lots"],
        "pagerank": a["pagerank"],
        "betweenness": a["betweenness"],
        "masked": bool(masked),
    }


def _graph_out(G: nx.Graph, keep: set, mask: bool, center: str | None = None) -> dict:
    sub = G.subgraph(keep)
    nodes = [_node_out(n, a, mask) for n, a in sub.nodes(data=True)]
    links = [
        {"source": _out_id(a, G.nodes[a], mask), "target": _out_id(c, G.nodes[c], mask), "type": e["type"], "weight": e["weight"]}
        for a, c, e in sub.edges(data=True)
    ]
    out = {
        "nodes": nodes,
        "links": links,
        "metrics": {
            "nodes": len(nodes),
            "edges": len(links),
            "clusters": len({x["cluster"] for x in nodes}),
            "density": float(nx.density(sub)) if len(nodes) > 1 else 0.0,
        },
        "source": "fallback",
    }
    if center:
        out["center"] = _out_id(center, G.nodes[center], mask)
    return out


def _rank(G: nx.Graph, n: str) -> tuple:
    a = G.nodes[n]
    return (a["risk_level"] == "qizil", a["pagerank"])


@router.get("")
def network(
    types: str | None = None,
    risk: str | None = Query(None, pattern="^(qizil|yashil)?$"),
    min_weight: int = Query(1, ge=1, le=1000),
    cluster: int | None = None,
    limit_nodes: int = Query(300, ge=10, le=MAX_NODES),
    mask: int = Query(1, ge=0, le=1),
):
    N = net()
    G = N.G
    tset = {t.strip() for t in types.split(",") if t.strip()} if types else None
    cand = [
        n for n, a in G.nodes(data=True)
        if (not tset or a["type"] in tset) and (not risk or a["risk_level"] == risk)
        and (cluster is None or a.get("cluster") == cluster)
    ]
    cset = set(cand)
    H = nx.Graph()
    H.add_nodes_from(cand)
    H.add_edges_from((a, c) for a, c, e in G.subgraph(cset).edges(data=True) if e["weight"] >= min_weight)
    # Seed with the highest-ranked nodes and pull in their neighbours, so the view stays connected.
    keep: set = set()
    for n in sorted((x for x in cand if H.degree(x) > 0), key=lambda x: _rank(G, x), reverse=True):
        if len(keep) >= limit_nodes:
            break
        keep.add(n)
        for nb in sorted(H[n], key=lambda x: G[n][x]["weight"], reverse=True):
            if len(keep) >= limit_nodes:
                break
            keep.add(nb)
    sub_edges = [(a, c) for a, c in H.edges() if a in keep and c in keep]
    K = nx.Graph()
    K.add_nodes_from((n, G.nodes[n]) for n in keep)
    K.add_edges_from((a, c, G[a][c]) for a, c in sub_edges)
    K.remove_nodes_from([n for n in list(K.nodes) if K.degree(n) == 0])
    out = _graph_out(K, set(K.nodes), bool(mask))
    out["metrics"]["total_nodes"] = G.number_of_nodes()
    out["metrics"]["total_edges"] = G.number_of_edges()
    return out


@router.get("/clusters")
def clusters(mask: int = Query(1, ge=0, le=1)):
    G = net().G
    by: dict[int, list[str]] = {}
    for n, a in G.nodes(data=True):
        by.setdefault(a.get("cluster", 0), []).append(n)
    out = []
    for c, ns in sorted(by.items(), key=lambda kv: -len(kv[1]))[:40]:
        top = sorted(ns, key=lambda n: G.nodes[n]["pagerank"], reverse=True)[:5]
        out.append({
            "cluster": c, "size": len(ns), "red": sum(1 for n in ns if G.nodes[n]["risk_level"] == "qizil"),
            "top": [{k: v for k, v in _node_out(n, G.nodes[n], bool(mask)).items() if k in ("id", "label", "type")} for n in top],
        })
    return {"clusters": out}


@router.get("/ego/{nid}")
def ego(nid: str, depth: int = Query(1, ge=1, le=2), limit_nodes: int = Query(200, ge=10, le=MAX_NODES),
        mask: int = Query(1, ge=0, le=1)):
    G = net().G
    n = _resolve(G, nid)
    if n is None:
        raise HTTPException(404, "Tugun topilmadi")
    reach = nx.single_source_shortest_path_length(G, n, cutoff=depth)
    keep = sorted(reach, key=lambda x: (x == n, -reach[x], G.nodes[x]["pagerank"]), reverse=True)[:limit_nodes]
    return _graph_out(G, set(keep), bool(mask), center=n)


@router.get("/node/{nid}")
def node(nid: str, mask: int = Query(1, ge=0, le=1)):
    N = net()
    G = N.G
    n = _resolve(G, nid)
    if n is None:
        raise HTTPException(404, "Tugun topilmadi")
    a = G.nodes[n]
    m = bool(mask)
    base = _node_out(n, a, m)
    d = lots().df
    col = "winner_stir" if a["type"] == "supplier" else "customer_stir"
    mine = d[d[col] == a["stir"]] if a.get("stir") else d.iloc[0:0]
    radar = [
        {"axis": I.t("rules")[k][0], "key": k, "value": float(mine[f"r_{k}"].mean()) if len(mine) else 0.0}
        for k in RULE_KEYS if f"r_{k}" in d
    ]
    partners = []
    for p in sorted(G[n], key=lambda x: G[n][x]["weight"], reverse=True)[:12]:
        pa = G.nodes[p]
        po = _node_out(p, pa, m)
        partners.append({"id": po["id"], "type": po["type"], "label": po["label"], "weight": G[n][p]["weight"],
                         "edge_type": G[n][p]["type"], "risk_level": po["risk_level"]})
    own = a.get("cluster", 0)
    cc = Counter(G.nodes[p].get("cluster", 0) for p in G[n] if G.nodes[p].get("cluster", 0) != own)
    sizes = Counter(x.get("cluster", 0) for _, x in G.nodes(data=True))
    nearest = [{"cluster": c, "size": sizes[c], "shared_links": k} for c, k in cc.most_common(3)]
    tl = []
    if len(mine):
        t = mine.assign(red=(mine["risk_level"] == "qizil")).groupby("month").agg(
            amount=("_amount", "sum"), lots=("deal_id", "size"), red=("red", "sum")).reset_index()
        tl = [{"month": r.month, "amount": float(r.amount), "lots": int(r.lots), "red": int(r.red)} for r in t.itertuples(index=False)]
    other = "customer" if a["type"] == "supplier" else "winner"
    last = []
    for r in mine.sort_values("protocol_date", ascending=False).head(20).to_dict("records"):
        cp_name, cp_stir, cp_person = r[f"{other}_name"], r[f"{other}_stir"], r[f"{other}_is_person"]
        last.append({
            "trade_id": int(r["trade_id"]), "deal_id": int(r["deal_id"]), "lot_number": r["lot_number"],
            "protocol_date": r["date_str"], "title": r["title"], "contract_amount": clean(r["contract_amount"]),
            "risk_score": int(r["risk_score"]), "risk_level": r["risk_level"],
            "counterparty": alias_for(cp_stir or cp_name) if (m and cp_person) else cp_name,
            "top_reason": (split_reasons(r.get("reasons", "")) or [""])[0],
        })
    base.update({
        "metrics": {"pagerank": a["pagerank"], "betweenness": a["betweenness"], "degree": int(G.degree(n)),
                    "lots": a["lots"], "contract_amount": a["amount"], "red_lots": a["red_lots"]},
        "radar": radar,
        "partners": partners,
        "nearest_clusters": nearest,
        "timeline": tl,
        "last_lots": last,
        "disclaimer": I.t("disclaimer"),
    })
    return base
