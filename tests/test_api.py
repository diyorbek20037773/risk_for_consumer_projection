"""Smoke tests for the Risk API (one per endpoint). Skips if data files are missing."""
import pytest

from api.store import resolve

if resolve("lot_scores") is None:
    pytest.skip("lot_scores.parquet not available (data/processed and data/demo)", allow_module_level=True)

from fastapi.testclient import TestClient  # noqa: E402

from api.labels import DISCLAIMER  # noqa: E402
from api.main import app  # noqa: E402

FORBIDDEN = ("qonunbuzarlik aniqlandi", "kartel", "jinoyat")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def red_lot(client):
    r = client.get("/api/lots", params={"level": "qizil", "limit": 1})
    assert r.status_code == 200
    items = r.json()["items"]
    if not items:
        pytest.skip("no red lots in data")
    return items[0]


@pytest.fixture(scope="module")
def protocol_trade(client):
    from api.store import protocols

    ids = sorted(protocols().trade_ids)
    return ids[0] if ids else None


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["lots"] > 0


def test_overview(client):
    j = client.get("/api/stats/overview").json()
    assert j["total_lots"] > 0
    assert 0 <= j["red_share"] <= 1
    assert j["by_month"] and "red" in j["by_month"][0]
    assert isinstance(j["top_red_lots"], list)


def test_lots_list_filters(client):
    j = client.get("/api/lots", params={"limit": 5}).json()
    assert j["total"] > 0 and len(j["items"]) == 5
    j = client.get("/api/lots", params={"level": "qizil", "limit": 50}).json()
    assert all(i["risk_level"] == "qizil" for i in j["items"])
    j = client.get("/api/lots", params={"sort": "amount", "order": "asc", "limit": 3, "min_score": 10}).json()
    amounts = [i["contract_amount"] or 0 for i in j["items"]]
    assert amounts == sorted(amounts)
    assert client.get("/api/lots", params={"level": "sariq"}).status_code == 422


def test_lot_detail(client, red_lot):
    j = client.get(f"/api/lots/{red_lot['trade_id']}").json()
    assert j["risk_level"] == "qizil"
    assert isinstance(j["reasons"], list)
    assert j["disclaimer"] == DISCLAIMER
    assert {"available", "bidders"} <= set(j["protocol"])
    text = str(j).lower()
    assert not any(w in text for w in FORBIDDEN)
    assert client.get("/api/lots/1").status_code == 404


def test_lot_detail_with_protocol(client, protocol_trade):
    if protocol_trade is None:
        pytest.skip("no protocol data")
    j = client.get(f"/api/lots/{protocol_trade}").json()
    assert j["protocol"]["available"] is True
    assert len(j["protocol"]["bidders"]) >= 1
    assert "commission" not in str(j["protocol"].keys()).replace("commission_size", "")


def test_company(client, red_lot):
    stir = red_lot["winner_stir"]
    if not stir:
        pytest.skip("red lot without winner STIR")
    r = client.get(f"/api/companies/{stir}")
    assert r.status_code == 200
    assert "roles" in r.json()


def test_graph(client, protocol_trade):
    j = client.get("/api/graph").json()
    assert {"nodes", "links", "stats"} <= set(j)
    assert len(j["nodes"]) <= 300
    if protocol_trade is not None:
        j = client.get("/api/graph", params={"trade_id": protocol_trade}).json()
        assert j["focus"]


def test_export_csv(client):
    r = client.get("/api/export/lots.csv", params={"level": "qizil", "limit": 10})
    assert r.status_code == 200
    body = r.content.decode("utf-8-sig")
    assert "Xavf balli" in body and "qonunbuzarlik faktini tasdiqlamaydi" in body


def test_report_pdf(client, red_lot):
    r = client.get(f"/api/report/{red_lot['trade_id']}.pdf")
    assert r.status_code == 200
    assert r.content[:4] == b"%PDF"


def test_mask_pseudonymises_persons(client):
    from api.store import lots

    d = lots().df
    p = d[d["winner_is_person"] & (d["winner_stir"] != "")]
    if p.empty:
        pytest.skip("no YTT winners")
    row = p.iloc[0]
    j = client.get(f"/api/lots/{int(row['trade_id'])}", params={"deal_id": int(row["deal_id"]), "mask": 1}).json()
    assert j["winner_name"].startswith("YTT-") and j["winner_stir"] == j["winner_name"]
    assert row["winner_name"] not in str(j)
    j0 = client.get(f"/api/lots/{int(row['trade_id'])}", params={"deal_id": int(row["deal_id"]), "mask": 0}).json()
    assert j0["winner_name"] == row["winner_name"]
    # alias resolves on the company page
    c = client.get(f"/api/companies/{j['winner_stir']}", params={"mask": 1})
    assert c.status_code == 200 and c.json()["name"].startswith("YTT-")


# ---------------------------------------------------------------- Committee queue / commission view
@pytest.fixture()
def review_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("REVIEW_STATE_PATH", str(tmp_path / "review_state.json"))
    return tmp_path / "review_state.json"


def test_nazorat_queue(client, review_tmp):
    j = client.get("/api/nazorat", params={"window": 0, "level": "qizil", "limit": 5}).json()
    assert {"kpis", "items", "chart", "audit", "settings"} <= set(j)
    assert len(j["chart"]) == 14
    assert j["kpis"]["capacity"] == j["settings"]["staff"] * j["settings"]["per_day"]
    assert all(i["risk_level"] == "qizil" for i in j["items"])


def test_review_workflow_and_audit(client, review_tmp):
    j = client.get("/api/nazorat", params={"window": 0, "limit": 1}).json()
    if not j["items"]:
        pytest.skip("no pre-contract lots")
    tid = j["items"][0]["trade_id"]
    r = client.post(f"/api/review/{tid}", json={"actor": "Inspektor 1", "status": "korib_chiqilmoqda", "assignee": "Inspektor 1"})
    assert r.status_code == 200 and r.json()["status"] == "korib_chiqilmoqda"
    # closing decisions need a reason
    assert client.post(f"/api/review/{tid}", json={"actor": "Inspektor 1", "status": "asossiz"}).status_code == 422
    # urgent purchases cannot get a stop recommendation
    assert client.post(f"/api/review/{tid}", json={"actor": "Inspektor 1", "urgent": True, "status": "toxtatish"}).status_code == 422
    # inspector beyond staff size is rejected
    assert client.post(f"/api/review/{tid}", json={"actor": "Inspektor 99", "status": "asossiz"}).status_code == 422
    audit = client.get("/api/review").json()["audit"]
    assert audit and audit[0]["actor"] == "Inspektor 1" and audit[0]["trade_id"] == tid
    assert review_tmp.exists()


def test_commission_view_hides_customer_supplier(client, review_tmp):
    """Routing rule: the commission never sees the overall score/level or customer–supplier reasons."""
    import json

    cust = client.get("/api/komissiya/customers").json()["customers"]
    if not cust:
        pytest.skip("no pre-contract lots")
    assert all("red" not in c for c in cust)
    lots_ = client.get("/api/komissiya/lots", params={"customer_stir": cust[0]["customer_stir"]}).json()["lots"]
    assert all("risk_score" not in l and "risk_level" not in l for l in lots_)
    rep = client.get(f"/api/komissiya/report/{lots_[0]['trade_id']}").json()
    txt = json.dumps(rep, ensure_ascii=False)
    for forbidden in ("risk_score", "risk_level", "captive_customer", "repeat_pair", "customer_supplier", "muqobil",
                      "Qo'shimcha tekshiruv Raqobat"):
        assert forbidden not in txt
    assert rep["ss"]["level"] in ("strong", "some", "none", "noprot")
    pdf = client.get(f"/api/komissiya/report/{lots_[0]['trade_id']}.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    assert client.post(f"/api/komissiya/action/{rep['trade_id']}", json={"action": "no_risk", "comment": ""}).status_code == 422
    ok = client.post(f"/api/komissiya/action/{rep['trade_id']}", json={"action": "explain", "comment": ""})
    assert ok.status_code == 200


def test_lot_by_full_lot_number(client, red_lot):
    r = client.get(f"/api/lots/{red_lot['lot_number']}")
    assert r.status_code == 200 and r.json()["trade_id"] == red_lot["trade_id"]


def test_languages(client, red_lot):
    for lang in ("uz", "ru", "en"):
        j = client.get(f"/api/lots/{red_lot['trade_id']}", params={"lang": lang}).json()
        assert j["disclaimer"] and j["verdict"]
    ru = client.get(f"/api/lots/{red_lot['trade_id']}", params={"lang": "ru"}).json()
    assert "Рекомендуется" in ru["level_label"] or "рекомендуется" in ru["level_label"]
