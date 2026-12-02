"""Smoke tests for api/network.py, mounted on a bare FastAPI app. Skips if graph files are missing."""
import re

import pytest

from api.store import resolve

if any(resolve(n) is None for n in ("graph_nodes", "graph_edges", "graph_clusters", "graph_timeline")):
    pytest.skip("graph_*.parquet not available - run `python -m ml.graph_build`", allow_module_level=True)

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.network import RADAR, router  # noqa: E402

FORBIDDEN = ("qonunbuzarlik aniqlandi", "kartel", "jinoyat", "firibgar", "aybdor", "til biriktirgan")
ALIAS = re.compile(r"^YTT-[0-9a-f]{6}$")
NODE_KEYS = {"id", "type", "label", "risk_score", "risk_level", "cluster", "size", "pagerank", "betweenness"}
LINK_KEYS = {"source", "target", "type", "weight"}


@pytest.fixture(scope="module")
def client():
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def overview(client):
    r = client.get("/api/network", params={"mask": 1})
    assert r.status_code == 200
    return r.json()


def _no_forbidden(payload) -> None:
    text = str(payload).lower()
    for w in FORBIDDEN:
        assert w not in text, w


def test_overview_contract(overview):
    j = overview
    assert set(j) >= {"nodes", "links", "metrics"}
    assert set(j["metrics"]) >= {"nodes", "edges", "clusters", "density"}
    assert 0 < len(j["nodes"]) <= 300
    ids = {n["id"] for n in j["nodes"]}
    for n in j["nodes"]:
        assert NODE_KEYS <= set(n)
        assert n["type"] in ("supplier", "customer", "category", "region")
        assert n["risk_level"] in ("qizil", "yashil")
        assert isinstance(n["cluster"], int)
    for link in j["links"]:
        assert LINK_KEYS <= set(link)
        assert link["type"] in ("contract", "cobid", "handoff", "sells", "located")
        assert link["source"] in ids and link["target"] in ids
    _no_forbidden(j)


def test_overview_filters(client):
    r = client.get("/api/network", params={"types": "supplier,customer", "risk": "qizil", "limit_nodes": 50})
    assert r.status_code == 200
    j = r.json()
    assert len(j["nodes"]) <= 50
    assert all(n["type"] in ("supplier", "customer") for n in j["nodes"])
    assert client.get("/api/network", params={"types": "bogus"}).status_code == 422
    assert client.get("/api/network", params={"limit_nodes": 801}).status_code == 422
    r = client.get("/api/network", params={"min_weight": 3, "limit_nodes": 100})
    assert all(link["weight"] >= 3 for link in r.json()["links"])


def test_masking_ids_are_aliases(client):
    j = client.get("/api/network", params={"mask": 1, "limit_nodes": 800, "sort": "risk"}).json()
    masked = [n for n in j["nodes"] if n.get("masked")]
    for n in masked:
        assert ALIAS.match(n["id"]) and n["label"] == n["id"] and n["stir"] == n["id"]
    if masked:
        jn = client.get(f"/api/network/node/{masked[0]['id']}", params={"mask": 1}).json()
        assert jn["id"] == masked[0]["id"] and jn["label"] == masked[0]["id"]


def test_node_profile(client, overview):
    core = [n for n in overview["nodes"] if n["type"] in ("supplier", "customer")]
    nid = core[0]["id"]
    r = client.get(f"/api/network/node/{nid}", params={"mask": 1})
    assert r.status_code == 200
    j = r.json()
    for k in ("id", "type", "label", "risk_score", "risk_level", "cluster", "metrics", "radar", "partners",
              "nearest_clusters", "timeline", "last_lots"):
        assert k in j, k
    assert set(j["metrics"]) >= {"pagerank", "betweenness", "degree", "lots", "contract_amount", "red_lots"}
    assert [a["axis"] for a in j["radar"]] == [lab for _, lab, _ in RADAR]
    assert all(0.0 <= a["value"] <= 1.0 for a in j["radar"])
    assert len(j["partners"]) <= 10
    for t in j["timeline"]:
        assert re.match(r"^\d{4}-\d{2}$", t["month"])
    assert len(j["last_lots"]) <= 20
    _no_forbidden(j)
    assert client.get("/api/network/node/does-not-exist").status_code == 404


def test_ego(client, overview):
    nid = overview["nodes"][0]["id"]
    for depth in (1, 2):
        r = client.get(f"/api/network/ego/{nid}", params={"depth": depth, "limit_nodes": 120})
        assert r.status_code == 200
        j = r.json()
        assert j["center"] == nid
        assert 1 <= len(j["nodes"]) <= 120
        centers = [n for n in j["nodes"] if n.get("is_center")]
        assert len(centers) == 1 and centers[0]["id"] == nid
    assert client.get(f"/api/network/ego/{nid}", params={"depth": 3}).status_code == 422


def test_clusters(client):
    r = client.get("/api/network/clusters", params={"mask": 1})
    assert r.status_code == 200
    cl = r.json()["clusters"]
    assert cl
    for c in cl[:10]:
        assert {"cluster", "size", "red", "top"} <= set(c)
        assert all({"id", "label", "type"} <= set(t) for t in c["top"])
