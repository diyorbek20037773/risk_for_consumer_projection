"""Refusal-chain groups (/api/groups). Skips if refusal_pairs.parquet is missing."""
import pytest

from api.store import resolve

if resolve("refusal_pairs") is None or resolve("lot_scores") is None:
    pytest.skip("refusal_pairs / lot_scores not available", allow_module_level=True)

import networkx as nx  # noqa: E402
import pandas as pd  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from api.masking import is_person  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_groups_match_ml_logic(client):
    p = pd.read_parquet(resolve("refusal_pairs"))
    pair_n = p.astype({"refuser": str, "taker": str}).groupby(["refuser", "taker"]).size()
    rep = nx.DiGraph([(a, b) for (a, b), w in pair_n.items() if w >= 2])
    comps = [c for c in nx.weakly_connected_components(rep) if len(c) >= 2]
    j = client.get("/api/groups", params={"limit": 500, "mask": 0}).json()
    assert j["total"] == len(comps)
    assert sorted(g["members"] for g in j["groups"]) == sorted(len(c) for c in comps)


def test_group_detail_and_lookup(client):
    j = client.get("/api/groups", params={"mask": 0}).json()
    if not j["groups"]:
        pytest.skip("no groups")
    g = client.get(f"/api/groups/{j['groups'][0]['id']}", params={"mask": 0}).json()
    ids = {n["id"] for n in g["nodes"]}
    assert all(e["source"] in ids and e["target"] in ids for e in g["edges"])
    assert sum(e["weight"] for e in g["edges"]) == g["stats"]["handoffs"] == len(g["lots"])
    for e in g["edges"]:
        if e["reciprocal"]:
            assert any(x["source"] == e["target"] and x["target"] == e["source"] for x in g["edges"])
    firm = g["nodes"][0]["id"]
    assert client.get(f"/api/groups/by-firm/{firm}").json()["group_id"] == g["id"]
    assert client.get(f"/api/groups/by-firm/s:{firm}").json()["group_id"] == g["id"]
    assert client.get("/api/groups/G99999").status_code == 404


def test_group_masks_individuals(client):
    j = client.get("/api/groups", params={"limit": 500, "mask": 0}).json()
    for s in j["groups"]:
        raw = client.get(f"/api/groups/{s['id']}", params={"mask": 0}).json()
        persons = [n for n in raw["nodes"] if is_person(n["name"], n["stir"])]
        if not persons:
            continue
        masked = client.get(f"/api/groups/{s['id']}", params={"mask": 1}).json()
        txt = str(masked)
        for n in persons:
            assert n["name"] not in txt
        assert any(n["name"].startswith("YTT-") for n in masked["nodes"])
        return
    pytest.skip("no individual entrepreneurs in groups")
