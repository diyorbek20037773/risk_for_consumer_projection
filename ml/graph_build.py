"""Multi-type procurement network + metrics -> data/processed/graph_*.parquet

  python -m ml.graph_build [--k 256] [--node-red-mult 2.0] [--sample N] [--out DIR]

Node types (id prefix):
  supplier  "s:<STIR>"   (or "s:h<sha1(normalised name)[:12]>" when only a name is known)
  customer  "c:<STIR>"
  category  "k:<NN.NN>"  first two levels of the icppa product classifier (enkt) code
  region    "r:<name>"   viloyat (icppa regionName)

Edge types (weight = number of lots; amount = UZS):
  contract  customer - supplier   etender deals with a winner (+ icppa lots with MADE_CONTRACT)
  cobid     supplier - supplier   both bid in the same parsed protocol lot (protocol_bids)
  handoff   supplier -> supplier  refusal -> reserve-winner hand-off (refusal_pairs), directed
  sells     supplier - category   icppa contracts, amount split equally across a lot's categories
  located   customer - region     icppa lots of the customer

Metrics:
  PageRank      directed supplier+customer graph (contract both ways, cobid both ways, handoff
                refuser -> taker), weight = lot count.
  Betweenness   undirected supplier+customer graph, hop count (unweighted), sampled with k sources
                (seed 42) on the largest connected component; other nodes get 0.
  Louvain       undirected supplier+customer graph, weight = lot count, seed 42. Category/region
                nodes get the cluster that holds most of their (weighted) neighbours.
  Node risk     from lot_scores (UZS etender lots): mean/max risk_score, red lots, red share.
                risk_level = 'qizil' if red_lots >= 1 AND red_share >= node_red_mult x global red-lot
                share (default 2x: red lots over-represented twice vs. the base rate). Descriptive
                only - no new model. The threshold used is written to graph_meta.json.
  Radar (0-1)   low competition, no price drop, concentration, repeat pairs, hand-offs, co-bid
                closeness (definitions in RADAR_DOC below).

Amounts: only UZS (currency 'Сум') etender deals contribute to amounts; USD/EUR/RUB deals count
as lots but not as amount (no FX source). icppa uses contractSumma_som.

All outputs are risk signals for review, not findings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

from api.network import person_like  # same YTT / person rule as the API mask
from api.store import clean_stir, norm_company

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed"
UZS = "Сум"
SUPPLIER_REFUSED = "Етказиб берувчи томонидан рад етилган"

RADAR_DOC = {
    "r_low_comp": "share of the node's etender lots with n_participants <= 2",
    "r_no_drop": "share of the node's etender lots with price drop < 1%",
    "r_concentration": "supplier: share of its contracts at its top customer; customer: share at its top supplier",
    "r_repeat": "share of the node's scored lots where the same supplier-customer pair had >= 1 prior win (pair_prior_wins)",
    "r_handoff": "refusal hand-off events (as refuser or taker / at this customer) per etender lot, capped at 1",
    "r_cobid": "max Jaccard with any co-bidding partner (pairs with >= 2 joint protocol lots); customer: max over pairs bidding in its lots",
}


def log(msg: str, t0: float) -> None:
    print(f"[{time.perf_counter() - t0:7.1f}s] {msg}", flush=True)


def _s(x) -> str:
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else str(x).strip()


def name_hash(name: str) -> str:
    return "h" + hashlib.sha1(norm_company(name).encode("utf-8")).hexdigest()[:12]


def sid(stir: str, name: str) -> str:
    return "s:" + stir if stir else "s:" + name_hash(name)


def cid(stir: str, name: str) -> str:
    return "c:" + stir if stir else "c:" + name_hash(name)


def _mode_name(df: pd.DataFrame, id_col: str, name_col: str) -> pd.Series:
    t = df.loc[df[name_col] != "", [id_col, name_col]]
    c = t.groupby([id_col, name_col]).size().reset_index(name="n").sort_values("n", ascending=False)
    return c.drop_duplicates(id_col).set_index(id_col)[name_col]


# ---------------------------------------------------------------------------- load
def load(src: Path, sample: int | None):
    deals = pd.read_parquet(src / "etender_deals.parquet")
    scores = pd.read_parquet(src / "lot_scores.parquet",
                             columns=["deal_id", "risk_score", "risk_level", "pair_prior_wins"])
    bids = pd.read_parquet(src / "protocol_bids.parquet")
    pl_path = src / "protocol_lots.parquet"
    plots = pd.read_parquet(pl_path) if pl_path.exists() else pd.DataFrame()
    refus = pd.read_parquet(src / "refusal_pairs.parquet")
    icppa = pd.read_parquet(src / "icppa_lots.parquet",
                            columns=["lotId", "organ", "organInn", "vendor", "vendorInn", "enktCodes", "enktNames",
                                     "regionName", "contractSumma_som", "date", "contractDate", "lotStatus"])
    if sample:
        deals = deals.sort_values("protocol_date").tail(sample)
        icppa = icppa.sort_values("date").tail(sample)
        refus = refus[refus["trade_id"].isin(deals["trade_id"])]
        bids = bids[bids["trade_id"].isin(deals["trade_id"])]
    return deals, scores, bids, plots, refus, icppa


# ---------------------------------------------------------------------------- build
def build(src: Path, k: int, node_red_mult: float, sample: int | None):
    t0 = time.perf_counter()
    timings: dict[str, float] = {}
    deals, scores, bids, plots, refus, icppa = load(src, sample)
    log(f"loaded deals={len(deals)} bids={len(bids)} refusals={len(refus)} icppa={len(icppa)}", t0)

    # ---- etender deals (contract edges) -------------------------------------
    d = deals.copy()
    for c in ("winner_name", "customer_name", "title", "lot_number", "currency", "deal_status"):
        d[c] = d[c].map(_s)
    d["winner_stir"] = d["winner_stir"].map(clean_stir)
    d["customer_stir"] = d["customer_stir"].map(clean_stir)
    d = d[(d["winner_stir"] != "") | (d["winner_name"] != "")]
    d = d.merge(scores, on="deal_id", how="left")
    d["sup"] = [sid(s, n) for s, n in zip(d["winner_stir"], d["winner_name"])]
    d["cus"] = [cid(s, n) for s, n in zip(d["customer_stir"], d["customer_name"])]
    d["amount"] = np.where(d["currency"] == UZS, d["contract_amount"].fillna(0.0), 0.0)
    d["scored"] = d["risk_score"].notna()
    d["red"] = (d["risk_level"] == "qizil").astype(int)
    d["month"] = d["protocol_date"].dt.strftime("%Y-%m")
    d["src"] = "etender"

    # ---- icppa contracts ----------------------------------------------------
    ic = icppa.copy()
    for c in ("organ", "vendor", "organInn", "vendorInn", "enktCodes", "enktNames", "regionName", "lotStatus"):
        ic[c] = ic[c].map(_s)
    ic["organInn"] = ic["organInn"].map(clean_stir)
    ic["vendorInn"] = ic["vendorInn"].map(clean_stir)
    ic["cus"] = [cid(s, n) for s, n in zip(ic["organInn"], ic["organ"])]
    ic["amount"] = ic["contractSumma_som"].fillna(0.0)
    ic["month"] = ic["contractDate"].fillna(ic["date"]).dt.strftime("%Y-%m")
    icc = ic[(ic["lotStatus"] == "MADE_CONTRACT") & (ic["vendorInn"] != "") & (ic["organInn"] != "")].copy()
    icc["sup"] = ["s:" + s for s in icc["vendorInn"]]

    # ---- names --------------------------------------------------------------
    sup_names = pd.concat([
        d[["sup", "winner_name"]].rename(columns={"sup": "id", "winner_name": "name"}),
        icc[["sup", "vendor"]].rename(columns={"sup": "id", "vendor": "name"}),
    ])
    cus_names = pd.concat([
        d[["cus", "customer_name"]].rename(columns={"cus": "id", "customer_name": "name"}),
        ic[["cus", "organ"]].rename(columns={"cus": "id", "organ": "name"}),
    ])

    # ---- contract edges -----------------------------------------------------
    con = pd.concat([
        d[["cus", "sup", "amount", "red", "scored", "month", "src"]],
        icc[["cus", "sup", "amount", "month"]].assign(red=0, scored=False, src="icppa"),
    ], ignore_index=True)
    con["is_et"] = (con["src"] == "etender").astype(int)
    e_con = con.groupby(["cus", "sup"]).agg(
        count=("amount", "size"), amount=("amount", "sum"), n_red=("red", "sum"),
        n_scored=("scored", "sum"), n_etender=("is_et", "sum"),
        first_month=("month", "min"), last_month=("month", "max"),
    ).reset_index().rename(columns={"cus": "source", "sup": "target"})
    e_con["type"] = "contract"
    e_con["directed"] = False
    log(f"contract edges {len(e_con)}", t0)

    # ---- protocol bidders -> supplier ids -----------------------------------
    name_to_stir: dict[str, str] = {}
    w = d.loc[d["winner_stir"] != "", ["winner_name", "winner_stir"]]
    w = w.assign(k=w["winner_name"].map(norm_company))
    w = w[w["k"] != ""].groupby(["k", "winner_stir"]).size().reset_index(name="n").sort_values("n")
    name_to_stir.update(dict(zip(w["k"], w["winner_stir"])))  # most frequent wins (sorted asc)
    for a, b in (("refuser_name", "refuser"), ("taker_name", "taker")):
        for nm, st in refus[[a, b]].itertuples(index=False):
            kk, ss = norm_company(nm), clean_stir(st)
            if kk and ss:
                name_to_stir.setdefault(kk, ss)
    if len(plots):
        for a, b in (("winner_name", "winner_stir"), ("reserve_name", "reserve_stir")):
            if a in plots and b in plots:
                for nm, st in plots[[a, b]].itertuples(index=False):
                    kk, ss = norm_company(nm), clean_stir(st)
                    if kk and ss:
                        name_to_stir[kk] = ss  # exact protocol match wins
    bb = bids.copy()
    bb["bidder_name"] = bb["bidder_name"].map(_s)
    bb = bb[bb["bidder_name"] != ""]
    bb["stir"] = bb["bidder_name"].map(lambda n: name_to_stir.get(norm_company(n), ""))
    bb["sup"] = [sid(s, n) for s, n in zip(bb["stir"], bb["bidder_name"])]
    bb["win"] = bb["is_winner"].fillna(False).astype(bool)
    bb = bb.groupby(["trade_id", "sup"], as_index=False).agg(win=("win", "max"), bidder_name=("bidder_name", "first"))
    stir_match = float((bb["sup"].str.startswith("s:h") == False).mean()) if len(bb) else 0.0  # noqa: E712
    sup_names = pd.concat([sup_names, bb[["sup", "bidder_name"]].rename(columns={"sup": "id", "bidder_name": "name"})])
    log(f"protocol bidders {len(bb)} rows, name->STIR match {stir_match:.1%}", t0)

    # ---- cobid edges + pair signals -----------------------------------------
    lots_of = bb.groupby("sup")["trade_id"].nunique().to_dict()
    pair_rows = []
    for tid, g in bb.groupby("trade_id"):
        ids = sorted(g["sup"].tolist())
        wins = dict(zip(g["sup"], g["win"]))
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                pair_rows.append((a, b, int(wins[a]), int(wins[b]), tid))
    pr_df = pd.DataFrame(pair_rows, columns=["source", "target", "wa", "wb", "trade_id"])
    if len(pr_df):
        e_cob = pr_df.groupby(["source", "target"]).agg(
            count=("trade_id", "nunique"), wins_source=("wa", "sum"), wins_target=("wb", "sum")).reset_index()
        la = e_cob["source"].map(lots_of)
        lb = e_cob["target"].map(lots_of)
        e_cob["jaccard"] = e_cob["count"] / (la + lb - e_cob["count"])
        mx = e_cob[["wins_source", "wins_target"]].max(axis=1)
        mn = e_cob[["wins_source", "wins_target"]].min(axis=1)
        # one side wins every joint lot, the other never wins against it
        e_cob["never_beat"] = (e_cob["count"] >= 2) & (mn == 0) & (mx == e_cob["count"])
    else:
        e_cob = pd.DataFrame(columns=["source", "target", "count", "wins_source", "wins_target", "jaccard", "never_beat"])
    e_cob["amount"] = 0.0
    e_cob["type"] = "cobid"
    e_cob["directed"] = False
    log(f"cobid edges {len(e_cob)} (pairs with >=2 joint lots: {int((e_cob['count'] >= 2).sum())})", t0)

    # ---- handoff edges ------------------------------------------------------
    rf = refus.copy()
    rf["refuser"] = rf["refuser"].map(clean_stir)
    rf["taker"] = rf["taker"].map(clean_stir)
    rf["refuser_name"] = rf["refuser_name"].map(_s)
    rf["taker_name"] = rf["taker_name"].map(_s)
    rf["source"] = [sid(s, n) for s, n in zip(rf["refuser"], rf["refuser_name"])]
    rf["target"] = [sid(s, n) for s, n in zip(rf["taker"], rf["taker_name"])]
    rf["cus"] = rf["customer_stir"].map(clean_stir).map(lambda s: "c:" + s if s else "")
    rf["amt"] = rf["taker_price"].fillna(0.0)
    rf["month"] = rf["taken_at"].fillna(rf["refused_at"]).dt.strftime("%Y-%m")
    e_hand = rf.groupby(["source", "target"]).agg(
        count=("trade_id", "nunique"), amount=("amt", "sum"),
        first_month=("month", "min"), last_month=("month", "max")).reset_index()
    e_hand["type"] = "handoff"
    e_hand["directed"] = True
    sup_names = pd.concat([sup_names,
                           rf[["source", "refuser_name"]].rename(columns={"source": "id", "refuser_name": "name"}),
                           rf[["target", "taker_name"]].rename(columns={"target": "id", "taker_name": "name"})])
    log(f"handoff edges {len(e_hand)}", t0)

    # ---- sells (supplier - category) ----------------------------------------
    sc = icc[["lotId", "sup", "amount", "enktCodes", "enktNames"]].copy()
    # pair each code with its product name; the two lists can differ in length -> pad names
    sc["pair"] = [list(zip(c.split("\n"), n.split("\n") + [""] * len(c.split("\n"))))
                  for c, n in zip(sc["enktCodes"], sc["enktNames"])]
    sc = sc.explode("pair").dropna(subset=["pair"])
    sc["code"] = sc["pair"].str[0]
    sc["pname"] = sc["pair"].str[1]
    sc["cat"] = sc["code"].fillna("").str.extract(r"^(\d{2}\.\d{2})")[0]
    sc = sc.dropna(subset=["cat"])
    cat_label = (sc.assign(pname=sc["pname"].fillna("").str.strip())
                 .groupby(["cat", "pname"]).size().reset_index(name="n")
                 .sort_values("n", ascending=False).drop_duplicates("cat").set_index("cat")["pname"])
    sc = sc.drop_duplicates(["lotId", "cat"])
    sc["share"] = sc["amount"] / sc.groupby("lotId")["cat"].transform("size")
    sc["cat"] = "k:" + sc["cat"]
    e_sell = sc.groupby(["sup", "cat"]).agg(count=("lotId", "nunique"), amount=("share", "sum")).reset_index()
    e_sell = e_sell.rename(columns={"sup": "source", "cat": "target"})
    e_sell["type"] = "sells"
    e_sell["directed"] = False
    log(f"sells edges {len(e_sell)}", t0)

    # ---- located (customer - region) ----------------------------------------
    lr = ic[(ic["regionName"] != "") & (ic["organInn"] != "")]
    e_loc = lr.groupby(["cus", "regionName"]).agg(count=("lotId", "nunique"), amount=("amount", "sum")).reset_index()
    e_loc["target"] = "r:" + e_loc["regionName"]
    e_loc = e_loc.rename(columns={"cus": "source"}).drop(columns=["regionName"])
    e_loc["type"] = "located"
    e_loc["directed"] = False
    cust_region = (e_loc.sort_values("count", ascending=False).drop_duplicates("source")
                   .set_index("source")["target"])
    log(f"located edges {len(e_loc)}", t0)

    edges = pd.concat([e_con, e_cob, e_hand, e_sell, e_loc], ignore_index=True)
    edges["count"] = edges["count"].astype(int)
    edges["weight"] = edges["count"].astype(float)
    edges["amount"] = edges["amount"].fillna(0.0).astype(float)
    for c in ("n_red", "n_scored", "n_etender", "wins_source", "wins_target"):
        edges[c] = edges[c].fillna(0).astype(int)
    edges["never_beat"] = edges["never_beat"].fillna(False).astype(bool)

    # ---- nodes --------------------------------------------------------------
    sup_ids = pd.Index(pd.unique(pd.concat([e_con["target"], e_cob["source"], e_cob["target"],
                                            e_hand["source"], e_hand["target"], e_sell["source"]])))
    cus_ids = pd.Index(pd.unique(pd.concat([e_con["source"], e_loc["source"]])))
    cat_ids = pd.Index(pd.unique(e_sell["target"]))
    reg_ids = pd.Index(pd.unique(e_loc["target"]))
    sname = _mode_name(sup_names, "id", "name")
    cname = _mode_name(cus_names, "id", "name")
    nodes = pd.concat([
        pd.DataFrame({"id": sup_ids, "type": "supplier", "name": sup_ids.map(sname)}),
        pd.DataFrame({"id": cus_ids, "type": "customer", "name": cus_ids.map(cname)}),
        pd.DataFrame({"id": cat_ids, "type": "category",
                      "name": [f"{c[2:]} · {cat_label.get(c[2:], '')}"[:80].rstrip(" ·") for c in cat_ids]}),
        pd.DataFrame({"id": reg_ids, "type": "region", "name": [r[2:] for r in reg_ids]}),
    ], ignore_index=True)
    nodes["name"] = nodes["name"].fillna("").astype(str)
    nodes["stir"] = np.where(nodes["type"].isin(["supplier", "customer"]) & ~nodes["id"].str.startswith(("s:h", "c:h")),
                             nodes["id"].str[2:], "")
    nodes = nodes.set_index("id")

    # lots / amount per role
    def role_stats(frame: pd.DataFrame, col: str) -> pd.DataFrame:
        return frame.groupby(col).agg(n_lots=("amount", "size"), total_amount=("amount", "sum"))

    st_sup = role_stats(con, "sup")
    st_cus = role_stats(con, "cus")
    nodes["n_lots"] = 0
    nodes["total_amount"] = 0.0
    for st in (st_sup, st_cus):
        idx = st.index.intersection(nodes.index)
        nodes.loc[idx, "n_lots"] = st.loc[idx, "n_lots"].values
        nodes.loc[idx, "total_amount"] = st.loc[idx, "total_amount"].values
    for frame, key in ((e_sell, "target"), (e_loc, "target")):
        g = frame.groupby(key).agg(n=("count", "sum"), a=("amount", "sum"))
        nodes.loc[g.index, "n_lots"] = g["n"].values
        nodes.loc[g.index, "total_amount"] = g["a"].values
    nodes["n_lots_etender"] = 0
    for col in ("sup", "cus"):
        g = d.groupby(col).size()
        nodes.loc[g.index, "n_lots_etender"] = g.values
    nodes["n_bids"] = 0
    g = bb.groupby("sup")["trade_id"].nunique()
    nodes.loc[g.index, "n_bids"] = g.values
    nodes["n_protocol_wins"] = 0
    g = bb.groupby("sup")["win"].sum()
    nodes.loc[g.index, "n_protocol_wins"] = g.values.astype(int)
    nodes["region"] = ""
    nodes.loc[cust_region.index, "region"] = cust_region.str[2:].values

    # ---- node risk (scored etender lots) ------------------------------------
    sd = d[d["scored"]]
    global_red = float(sd["red"].mean()) if len(sd) else 0.0
    red_thr = node_red_mult * global_red
    for c in ("risk_mean", "risk_max", "red_share"):
        nodes[c] = np.nan
    nodes["red_lots"] = 0
    nodes["n_scored"] = 0
    for col in ("sup", "cus"):
        g = sd.groupby(col).agg(risk_mean=("risk_score", "mean"), risk_max=("risk_score", "max"),
                                red_lots=("red", "sum"), n_scored=("red", "size"))
        g["red_share"] = g["red_lots"] / g["n_scored"]
        for c in g.columns:
            nodes.loc[g.index, c] = g[c].values
    # region risk: etender lots of customers whose modal icppa region is this region
    sd_reg = sd.assign(reg=sd["cus"].map(cust_region)).dropna(subset=["reg"])
    g = sd_reg.groupby("reg").agg(risk_mean=("risk_score", "mean"), risk_max=("risk_score", "max"),
                                  red_lots=("red", "sum"), n_scored=("red", "size"))
    g["red_share"] = g["red_lots"] / g["n_scored"]
    for c in g.columns:
        nodes.loc[g.index.intersection(nodes.index), c] = g.loc[g.index.intersection(nodes.index), c].values
    nodes["red_lots"] = nodes["red_lots"].astype(int)
    nodes["n_scored"] = nodes["n_scored"].astype(int)
    nodes["risk_level"] = np.where((nodes["red_lots"] >= 1) & (nodes["red_share"].fillna(0) >= red_thr),
                                   "qizil", "yashil")
    # node risk_score shown in the UI: mean lot score (descriptive)
    nodes["risk_score"] = nodes["risk_mean"].round(1)

    # ---- radar --------------------------------------------------------------
    for c in RADAR_DOC:
        nodes[c] = 0.0
    d["low_comp"] = (d["n_participants"] <= 2).astype(float)
    d["no_drop"] = np.where(d["price_drop"].notna(), (d["price_drop"] < 0.01).astype(float), np.nan)
    d["repeat"] = np.where(d["pair_prior_wins"].notna(), (d["pair_prior_wins"] >= 1).astype(float), np.nan)
    for col in ("sup", "cus"):
        g = d.groupby(col).agg(r_low_comp=("low_comp", "mean"), r_no_drop=("no_drop", "mean"),
                               r_repeat=("repeat", "mean"))
        for c in g.columns:
            nodes.loc[g.index, c] = g[c].fillna(0.0).values
    # concentration
    top_s = e_con.groupby("target")["count"].agg(["max", "sum"])
    nodes.loc[top_s.index, "r_concentration"] = (top_s["max"] / top_s["sum"]).values
    top_c = e_con.groupby("source")["count"].agg(["max", "sum"])
    nodes.loc[top_c.index, "r_concentration"] = (top_c["max"] / top_c["sum"]).values
    # hand-offs
    ev = pd.concat([rf["source"], rf["target"]]).value_counts()
    base = nodes.loc[ev.index, "n_lots_etender"].clip(lower=1)
    nodes.loc[ev.index, "r_handoff"] = (ev / base).clip(upper=1.0).values
    nodes.loc[ev.index, "n_handoff"] = ev.values
    ch = rf[rf["cus"] != ""].groupby("cus")["trade_id"].nunique()
    ch = ch[ch.index.isin(nodes.index)]
    nodes.loc[ch.index, "r_handoff"] = (ch / nodes.loc[ch.index, "n_lots_etender"].clip(lower=1)).clip(upper=1.0).values
    nodes.loc[ch.index, "n_handoff"] = ch.values
    nodes["n_handoff"] = nodes["n_handoff"].fillna(0).astype(int)
    # co-bid closeness
    strong = e_cob[e_cob["count"] >= 2]
    if len(strong):
        mj = pd.concat([strong[["source", "jaccard"]].rename(columns={"source": "id"}),
                        strong[["target", "jaccard"]].rename(columns={"target": "id"})]).groupby("id")["jaccard"].max()
        nodes.loc[mj.index, "r_cobid"] = mj.values
        # customers: max Jaccard among strong pairs that bid in the customer's protocol lots
        tcus = d.drop_duplicates("trade_id").set_index("trade_id")["cus"]
        pp = pr_df.merge(strong[["source", "target", "jaccard"]], on=["source", "target"])
        pp["cus"] = pp["trade_id"].map(tcus)
        cj = pp.dropna(subset=["cus"]).groupby("cus")["jaccard"].max()
        cj = cj[cj.index.isin(nodes.index)]
        nodes.loc[cj.index, "r_cobid"] = cj.values
    log("node stats + radar done", t0)

    # ---- graph metrics ------------------------------------------------------
    sc_types = {"contract", "cobid", "handoff"}
    core = edges[edges["type"].isin(sc_types)]
    t = time.perf_counter()
    DG = nx.DiGraph()
    DG.add_nodes_from(nodes.index[nodes["type"].isin(["supplier", "customer"])])
    for a, b, w, typ in core[["source", "target", "weight", "type"]].itertuples(index=False):
        pairs = [(a, b)] if typ == "handoff" else [(a, b), (b, a)]
        for u, v in pairs:
            if DG.has_edge(u, v):
                DG[u][v]["weight"] += w
            else:
                DG.add_edge(u, v, weight=w)
    pr = nx.pagerank(DG, weight="weight", alpha=0.85)
    timings["pagerank_s"] = round(time.perf_counter() - t, 2)
    log(f"pagerank {timings['pagerank_s']}s on {DG.number_of_nodes()} nodes / {DG.number_of_edges()} arcs", t0)

    UG = nx.Graph()
    UG.add_nodes_from(DG.nodes)
    for a, b, w in core[["source", "target", "weight"]].itertuples(index=False):
        if a == b:
            continue
        if UG.has_edge(a, b):
            UG[a][b]["weight"] += w
        else:
            UG.add_edge(a, b, weight=w)
    t = time.perf_counter()
    comps = sorted(nx.connected_components(UG), key=len, reverse=True)
    lcc = UG.subgraph(comps[0]) if comps else UG
    k_used = min(k, lcc.number_of_nodes())
    bc = nx.betweenness_centrality(lcc, k=k_used, seed=42, normalized=True, weight=None) if k_used > 1 else {}
    timings["betweenness_s"] = round(time.perf_counter() - t, 2)
    timings["betweenness_k"] = k_used
    timings["lcc_nodes"] = lcc.number_of_nodes()
    log(f"betweenness k={k_used} on LCC {lcc.number_of_nodes()} nodes: {timings['betweenness_s']}s", t0)

    t = time.perf_counter()
    parts = nx.community.louvain_communities(UG, weight="weight", seed=42)
    parts = sorted(parts, key=lambda p: (-len(p), min(p)))
    comm = {n: i for i, p in enumerate(parts) for n in p}
    timings["louvain_s"] = round(time.perf_counter() - t, 2)
    timings["n_components"] = len(comps)
    log(f"louvain {len(parts)} communities: {timings['louvain_s']}s", t0)

    nodes["pagerank"] = nodes.index.map(pr).astype(float)
    nodes["pagerank"] = nodes["pagerank"].fillna(0.0)
    nodes["betweenness"] = nodes.index.map(bc).astype(float)
    nodes["betweenness"] = nodes["betweenness"].fillna(0.0)
    nodes["cluster"] = nodes.index.map(comm)
    # context nodes: cluster with the largest weighted share of their neighbours
    ctx = edges[edges["type"].isin(["sells", "located"])].copy()
    ctx["ctx"] = ctx["target"]   # category / region
    ctx["nb"] = ctx["source"]    # supplier / customer
    ctx["cl"] = ctx["nb"].map(comm)
    cc = ctx.dropna(subset=["cl"]).groupby(["ctx", "cl"])["weight"].sum().reset_index()
    cc = cc.sort_values("weight", ascending=False).drop_duplicates("ctx").set_index("ctx")["cl"]
    nodes.loc[cc.index, "cluster"] = cc.values
    nodes["cluster"] = nodes["cluster"].fillna(-1).astype(int)

    # degree on the full multi-type graph (distinct neighbours) and weighted degree (sum of lot counts)
    und = pd.concat([edges[["source", "target", "weight"]],
                     edges[["target", "source", "weight"]].rename(columns={"target": "source", "source": "target"})])
    nodes["degree"] = und.groupby("source")["target"].nunique().reindex(nodes.index).fillna(0).astype(int)
    nodes["weighted_degree"] = und.groupby("source")["weight"].sum().reindex(nodes.index).fillna(0.0)

    # ---- clusters -----------------------------------------------------------
    sc_nodes = nodes[nodes["type"].isin(["supplier", "customer"])]
    ce = core.assign(cs=core["source"].map(comm), ct=core["target"].map(comm))
    inner = ce[ce["cs"] == ce["ct"]]
    inner_con = inner[inner["type"] == "contract"]
    ccount = inner.groupby("cs").size()
    camount = inner_con.groupby("cs")["amount"].sum()
    clots = inner_con.groupby("cs")["count"].sum()
    cred = inner_con.groupby("cs")["n_red"].sum()
    cscored = inner_con.groupby("cs")["n_scored"].sum()
    cnt_cob = inner[inner["type"] == "cobid"].groupby("cs").size()
    cnt_hand = inner[inner["type"] == "handoff"].groupby("cs").size()
    regs = sc_nodes[sc_nodes["region"] != ""].groupby("cluster")["region"]
    n_regions = regs.nunique()
    top_region = regs.agg(lambda x: x.value_counts().index[0])
    sells = e_sell.assign(cl=e_sell["source"].map(comm)).dropna(subset=["cl"])
    top_cat = (sells.groupby(["cl", "target"])["count"].sum().reset_index().sort_values("count", ascending=False)
               .drop_duplicates("cl").set_index("cl")["target"])
    top_members = (sc_nodes.sort_values(["pagerank", "n_lots"], ascending=False).reset_index()
                   .groupby("cluster")["id"].agg(lambda x: json.dumps(list(x[:5]))))
    g = sc_nodes.assign(is_sup=sc_nodes["type"] == "supplier", is_q=sc_nodes["risk_level"] == "qizil")
    clusters = g.groupby("cluster").agg(n_nodes=("type", "size"), n_suppliers=("is_sup", "sum"),
                                        n_qizil_nodes=("is_q", "sum"), pagerank_sum=("pagerank", "sum"))
    clusters["n_customers"] = clusters["n_nodes"] - clusters["n_suppliers"]
    ix = clusters.index
    clusters["n_edges"] = ccount.reindex(ix).fillna(0).astype(int)
    n_ = clusters["n_nodes"]
    clusters["density"] = np.where(n_ > 1, 2 * clusters["n_edges"] / (n_ * (n_ - 1)).clip(lower=1), 0.0)
    clusters["n_cobid_edges"] = cnt_cob.reindex(ix).fillna(0).astype(int)
    clusters["n_handoff_edges"] = cnt_hand.reindex(ix).fillna(0).astype(int)
    clusters["n_lots"] = clots.reindex(ix).fillna(0).astype(int)
    clusters["total_amount"] = camount.reindex(ix).fillna(0.0)
    clusters["red_lots"] = cred.reindex(ix).fillna(0).astype(int)
    clusters["scored_lots"] = cscored.reindex(ix).fillna(0).astype(int)
    clusters["red_share"] = np.where(clusters["scored_lots"] > 0,
                                     clusters["red_lots"] / clusters["scored_lots"].clip(lower=1), 0.0)
    clusters["n_regions"] = n_regions.reindex(ix).fillna(0).astype(int)
    clusters["top_region"] = top_region.reindex(ix).fillna("")
    clusters["top_category"] = top_cat.reindex(ix).fillna("").astype(str)
    clusters["top_members"] = top_members.reindex(ix).fillna("[]")
    for c in ("n_suppliers", "n_qizil_nodes", "n_customers", "n_nodes"):
        clusters[c] = clusters[c].astype(int)
    clusters = clusters.reset_index()[[
        "cluster", "n_nodes", "n_suppliers", "n_customers", "n_edges", "density", "n_cobid_edges",
        "n_handoff_edges", "n_lots", "total_amount", "red_lots", "scored_lots", "red_share", "n_qizil_nodes",
        "pagerank_sum", "n_regions", "top_region", "top_category", "top_members"]]
    log(f"clusters table {len(clusters)}", t0)

    # ---- timeline -----------------------------------------------------------
    tl = pd.concat([
        con[["sup", "month", "amount", "red"]].rename(columns={"sup": "node_id"}),
        con[["cus", "month", "amount", "red"]].rename(columns={"cus": "node_id"}),
    ])
    timeline = tl.dropna(subset=["month"]).groupby(["node_id", "month"]).agg(
        lots=("amount", "size"), amount=("amount", "sum"), red=("red", "sum")).reset_index()
    timeline["red"] = timeline["red"].astype(int)
    log(f"timeline rows {len(timeline)}", t0)

    nodes = nodes.reset_index()
    core_mask = nodes["type"].isin(["supplier", "customer"])
    nodes["is_person"] = False
    nodes.loc[core_mask, "is_person"] = [person_like(n, s) for n, s in
                                         zip(nodes.loc[core_mask, "name"], nodes.loc[core_mask, "stir"])]
    nodes["is_person"] = nodes["is_person"].astype(bool)
    cols = ["id", "type", "name", "stir", "is_person", "region", "cluster", "degree", "weighted_degree", "n_lots", "n_lots_etender",
            "n_bids", "n_protocol_wins", "n_handoff", "total_amount", "n_scored", "red_lots", "red_share",
            "risk_mean", "risk_max", "risk_score", "risk_level", "pagerank", "betweenness", *RADAR_DOC.keys()]
    nodes = nodes[cols]
    ecols = ["source", "target", "type", "directed", "weight", "count", "amount", "n_red", "n_scored", "n_etender",
             "jaccard", "wins_source", "wins_target", "never_beat", "first_month", "last_month"]
    edges = edges[ecols]
    meta = {
        "built_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        "sample": sample,
        "global_red_share": global_red,
        "node_red_mult": node_red_mult,
        "node_red_threshold": red_thr,
        "protocol_name_stir_match": stir_match,
        "radar": RADAR_DOC,
        "timings": timings,
        "counts": {
            "nodes": nodes["type"].value_counts().to_dict(),
            "edges": edges["type"].value_counts().to_dict(),
            "clusters": int(len(clusters)),
            "qizil_nodes": nodes[nodes["risk_level"] == "qizil"]["type"].value_counts().to_dict(),
            "person_nodes": int(nodes["is_person"].sum()),
        },
    }
    timings["total_s"] = round(time.perf_counter() - t0, 2)
    return nodes, edges, clusters, timeline, meta


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--out", type=Path, default=SRC)
    ap.add_argument("--k", type=int, default=256, help="betweenness sample size (source nodes)")
    ap.add_argument("--node-red-mult", type=float, default=2.0,
                    help="node is 'qizil' if red_share >= mult x global red-lot share (and >= 1 red lot)")
    ap.add_argument("--sample", type=int, default=None, help="use only the N most recent deals / icppa lots")
    args = ap.parse_args()
    nodes, edges, clusters, timeline, meta = build(args.src, args.k, args.node_red_mult, args.sample)
    args.out.mkdir(parents=True, exist_ok=True)
    nodes.to_parquet(args.out / "graph_nodes.parquet", index=False)
    edges.to_parquet(args.out / "graph_edges.parquet", index=False)
    clusters.to_parquet(args.out / "graph_clusters.parquet", index=False)
    timeline.to_parquet(args.out / "graph_timeline.parquet", index=False)
    (args.out / "graph_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2, default=str),
                                             encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("counts", "timings", "node_red_threshold", "protocol_name_stir_match")},
                     ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
