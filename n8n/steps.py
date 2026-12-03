"""Small CLI steps called by the n8n "architecture" workflow (n8n/workflows/04_architecture.json).

Each step prints ONE line of JSON to stdout, so an n8n Code node can parse it.
Data come from local cached tables (data/processed); nothing here scrapes live sites.

  python n8n/steps.py source orginfo|etender|protocols|gemini
  python n8n/steps.py store
  python n8n/steps.py graph
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"


def out(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False, default=str))


def src_orginfo() -> dict:
    d = pd.read_parquet(P / "registry_org.parquet")
    return {"source": "orginfo", "label": "OrgInfo — kompaniyalar, rahbarlar", "rows": len(d),
            "companies": int(d["stir"].nunique()),
            "with_director": int(d["director_hash"].notna().sum()),
            "unique_addresses": int(d["address_house_key"].nunique()),
            "note": "persons stored only as salted hashes"}


def src_etender() -> dict:
    d = pd.read_parquet(P / "etender_deals.parquet", columns=["trade_id", "protocol_date", "customer_stir", "winner_stir", "n_participants"])
    dt = pd.to_datetime(d["protocol_date"], errors="coerce")
    return {"source": "etender", "label": "eTender — lotlar, ğoliblar", "rows": len(d),
            "customers": int(d["customer_stir"].nunique()), "winners": int(d["winner_stir"].nunique()),
            "date_from": str(dt.min().date()), "date_to": str(dt.max().date()),
            "share_le2_bidders": round(float((d["n_participants"] <= 2).mean()), 3)}


def src_protocols() -> dict:
    d = pd.read_parquet(P / "protocol_bids.parquet", columns=["trade_id", "bidder_name", "price_total", "submitted_at"])
    return {"source": "protocols", "label": "Bayonnomalar (PDF) — takliflar", "rows": len(d),
            "lots": int(d["trade_id"].nunique()), "with_price": int(d["price_total"].notna().sum()),
            "with_submit_time": int(d["submitted_at"].notna().sum())}


def src_gemini() -> dict:
    """Optional enrichment: classify a few PUBLIC lot titles into sectors. No persons, no STIRs are sent."""
    keyf = ROOT / "docs" / "gemini_api.md"
    if not keyf.exists():
        return {"source": "gemini", "label": "Gemini API — qöşimça kontekst", "status": "skipped", "reason": "no key"}
    d = pd.read_parquet(P / "etender_deals.parquet", columns=["trade_id", "title", "protocol_date"])
    sample = d.dropna(subset=["title"]).sort_values("protocol_date").tail(5)
    items = [{"trade_id": int(r.trade_id), "title": str(r.title)[:160]} for r in sample.itertuples()]
    prompt = ("Classify each public procurement lot title into one short sector name in Uzbek Latin "
              "(e.g. qurilish, IT, tibbiyot, oziq-ovqat, transport, xizmatlar). Return JSON list of "
              "{trade_id, sector}. Do not invent anything else.\n" + json.dumps(items, ensure_ascii=False))
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}}
    key = keyf.read_text().strip()
    for model in ("gemini-flash-latest", "gemini-3.8-flash", "gemini-flash-lite-latest"):
        try:
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
            r = json.load(urllib.request.urlopen(req, timeout=60))
            txt = r["candidates"][0]["content"]["parts"][0]["text"]
            return {"source": "gemini", "label": "Gemini API — qöşimça kontekst", "status": "ok", "model": model,
                    "rows": len(items), "sectors": json.loads(txt)}
        except Exception as e:  # noqa: BLE001
            last = str(e)[:200]
    return {"source": "gemini", "label": "Gemini API — qöşimça kontekst", "status": "skipped", "reason": last}


def store() -> dict:
    import duckdb
    con = duckdb.connect()
    tables = {}
    for name in ("etender_deals", "protocol_bids", "registry_org", "lot_scores", "graph_nodes", "graph_edges"):
        f = P / f"{name}.parquet"
        if f.exists():
            tables[name] = con.execute(f"select count(*) from read_parquet('{f.as_posix()}')").fetchone()[0]
    return {"step": "store", "label": "Markaziy baza (Parquet + DuckDB)", "tables": tables}


def graph() -> dict:
    import networkx as nx
    e = pd.read_parquet(P / "graph_edges.parquet", columns=["source", "target", "type", "weight"])
    e = e[e["type"].isin(["cobid", "handoff"])]
    g = nx.Graph()
    for r in e.itertuples():
        w = float(r.weight or 1)
        if g.has_edge(r.source, r.target):
            g[r.source][r.target]["weight"] += w
        else:
            g.add_edge(r.source, r.target, weight=w)
    comms = nx.community.louvain_communities(g, weight="weight", seed=42)
    sizes = sorted((len(c) for c in comms), reverse=True)
    return {"step": "graph", "label": "Python (NetworkX) — boğliqlik grafi",
            "edges_used": {"cobid": int((e["type"] == "cobid").sum()), "handoff": int((e["type"] == "handoff").sum())},
            "nodes": g.number_of_nodes(), "edges": g.number_of_edges(),
            "components": nx.number_connected_components(g),
            "communities": len(comms), "largest_communities": sizes[:5]}


def main() -> None:
    a = sys.argv[1:]
    if a[:1] == ["source"]:
        out({"orginfo": src_orginfo, "etender": src_etender, "protocols": src_protocols, "gemini": src_gemini}[a[1]]())
    elif a[:1] == ["store"]:
        out(store())
    elif a[:1] == ["graph"]:
        out(graph())
    elif a[:1] == ["cases"]:
        d = json.loads((ROOT / "data" / "agent" / "agent_cases.json").read_text(encoding="utf-8"))
        keep = ("trade_id", "title", "customer", "amount_som", "score", "status", "evidence_uz", "checks_uz", "vm653", "source_urls")
        out({"meta": d.get("meta", {}), "cases": [{k: c.get(k) for k in keep} for c in d.get("cases", [])]})
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
