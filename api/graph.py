"""Co-bidding network from protocol bids (nodes = bidders, links = lots bid together)."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

import networkx as nx
import pandas as pd

from .store import cache, lots, protocols

MAX_NODES = 300


@dataclass
class FullGraph:
    G: nx.Graph
    community: dict
    n_communities: int


def _build() -> FullGraph:
    b = protocols().bids
    G = nx.Graph()
    if len(b) == 0:
        return FullGraph(G, {}, 0)
    d = lots().df
    red_trades = set(d.loc[d["risk_level"] == "qizil", "trade_id"].tolist())
    wins_all = d[d["winner_stir"] != ""].groupby("winner_stir").size().to_dict()
    red_wins = d[(d["winner_stir"] != "") & (d["risk_level"] == "qizil")].groupby("winner_stir").size().to_dict()

    bids_n: Counter = Counter()
    pwins: Counter = Counter()
    red_inv: Counter = Counter()
    trades_of: dict = defaultdict(list)
    meta = {}
    edges: dict = defaultdict(lambda: {"weight": 0, "trades": []})
    for tid, g in b.groupby("trade_id"):
        nodes = list(dict.fromkeys(g["node_id"]))
        win = set(g.loc[g["is_winner"].fillna(False).astype(bool), "node_id"])
        for n in nodes:
            bids_n[n] += 1
            trades_of[n].append(int(tid))
            if n in win:
                pwins[n] += 1
            if tid in red_trades:
                red_inv[n] += 1
        for i, a in enumerate(nodes):
            for c in nodes[i + 1:]:
                e = edges[tuple(sorted((a, c)))]
                e["weight"] += 1
                if len(e["trades"]) < 20:
                    e["trades"].append(int(tid))
    for r in b.drop_duplicates("node_id").itertuples(index=False):
        meta[r.node_id] = {"name": r.bidder_name, "stir": r.stir, "is_person": bool(r.is_person), "alias": r.alias}
    for n, m in meta.items():
        stir = m["stir"]
        G.add_node(
            n, **m,
            bids=int(bids_n[n]),
            protocol_wins=int(pwins[n]),
            wins=int(wins_all.get(stir, pwins[n])) if stir else int(pwins[n]),
            red_lots=int(red_inv[n] + (red_wins.get(stir, 0) if stir else 0)),
            trades=trades_of[n][:30],
        )
    for (a, c), e in edges.items():
        G.add_edge(a, c, weight=e["weight"], trades=e["trades"])
    comm: dict = {}
    if G.number_of_edges():
        parts = nx.community.louvain_communities(G, weight="weight", seed=42)
        parts = sorted(parts, key=len, reverse=True)
        for i, p in enumerate(parts):
            for n in p:
                comm[n] = i
    else:
        for i, n in enumerate(G.nodes):
            comm[n] = i
    return FullGraph(G, comm, len(set(comm.values())))


def full_graph() -> FullGraph:
    return cache.derived("graph", ("protocol_bids", "protocol_lots", "lot_scores"), _build)


def _resolve_node(F: FullGraph, company: str) -> str | None:
    if company in F.G:
        return company
    for n, a in F.G.nodes(data=True):
        if a.get("alias") == company or a.get("stir") == company:
            return n
    alias_stir = lots().alias_to_stir.get(company)
    if alias_stir and alias_stir in F.G:
        return alias_stir
    return None


def query(trade_id: int | None, company: str | None, min_weight: int, mask: bool, limit: int = MAX_NODES) -> dict:
    F = full_graph()
    G = F.G
    if min_weight > 1:
        H = nx.Graph()
        H.add_nodes_from(G.nodes(data=True))
        H.add_edges_from((a, c, e) for a, c, e in G.edges(data=True) if e["weight"] >= min_weight)
    else:
        H = G
    focus: list[str] = []
    message = None
    if trade_id is not None:
        b = protocols().bids
        focus = list(dict.fromkeys(b.loc[b["trade_id"] == trade_id, "node_id"])) if len(b) else []
        focus = [n for n in focus if n in H]
        if not focus:
            d = lots().df
            ws = [s for s in d.loc[d["trade_id"] == trade_id, "winner_stir"] if s]
            focus = [s for s in ws if s in H]
            if not focus:
                message = "Bu savdo uchun bayonnoma ma'lumoti hali yuklanmagan — umumiy tarmoq ko'rsatilmoqda."
    elif company:
        n = _resolve_node(F, company)
        if n:
            focus = [n]
        else:
            message = "Bu kompaniya bayonnomalarda topilmadi — umumiy tarmoq ko'rsatilmoqda."

    if focus:
        keep: set = set()
        for f in focus:
            keep |= set(nx.single_source_shortest_path_length(H, f, cutoff=2).keys())
    else:
        keep = {n for n in H.nodes if H.degree(n) > 0} or set(H.nodes)
    truncated = False
    if len(keep) > limit:
        truncated = True
        ranked = sorted(
            keep,
            key=lambda n: (n in focus, H.nodes[n]["red_lots"] > 0, H.degree(n, weight="weight"), H.nodes[n]["bids"]),
            reverse=True,
        )
        keep = set(ranked[:limit])
    sub = H.subgraph(keep)

    def nid(n: str) -> str:
        a = H.nodes[n]
        return a["alias"] if (mask and a["is_person"] and a["alias"]) else n

    nodes = []
    for n, a in sub.nodes(data=True):
        masked = mask and a["is_person"]
        nodes.append({
            "id": nid(n),
            "name": a["alias"] if masked else a["name"],
            "stir": (a["alias"] if masked else a["stir"]) or None,
            "masked": bool(masked),
            "wins": a["wins"],
            "protocol_wins": a["protocol_wins"],
            "bids": a["bids"],
            "red_lots": a["red_lots"],
            "risk": a["red_lots"] > 0,
            "community": F.community.get(n, 0),
            "degree": int(sub.degree(n)),
            "trades": a["trades"],
            "focus": n in focus,
        })
    links = [
        {"source": nid(a), "target": nid(c), "weight": e["weight"], "trades": e["trades"]}
        for a, c, e in sub.edges(data=True)
    ]
    return {
        "nodes": nodes,
        "links": links,
        "focus": [nid(f) for f in focus],
        "message": message,
        "stats": {
            "nodes_total": G.number_of_nodes(),
            "links_total": G.number_of_edges(),
            "communities": F.n_communities,
            "protocol_lots": len(protocols().trade_ids),
            "truncated": truncated,
            "shown_nodes": len(nodes),
            "shown_links": len(links),
        },
    }
