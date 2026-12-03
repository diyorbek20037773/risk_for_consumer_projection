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


# ---------------------------------------------------------------- PU review priority + checks
def _pu_trade():
    from api.pu import pu_map

    m = pu_map()
    if not m:
        pytest.skip("pu_scores not available")
    from api.store import lots

    have = set(lots().df["trade_id"].tolist())
    for tid in m:
        if tid in have:
            return tid
    pytest.skip("no scored lot with a PU score")


def test_pu_fields_rank_only(client):
    tid = _pu_trade()
    j = client.get(f"/api/lots/{tid}").json()
    pu = j["pu"]
    assert pu["available"] is True
    assert 1 <= pu["top_pct"] <= 100
    assert "score" not in pu  # the uncalibrated score is never exposed, only its rank
    assert isinstance(pu["reasons"], list) and isinstance(pu["checks"], list)
    assert all("check" in x for x in j["reason_items"])


def test_commission_has_no_route_b_checks(client):
    import json as _json

    from api.service import signals
    from api.store import lots

    d = lots().df
    if "signals_json" not in d.columns:
        pytest.skip("v1 model file")
    cust = client.get("/api/komissiya/customers").json()["customers"]
    if not cust:
        pytest.skip("no pre-contract lots")
    checked = 0
    for c in cust[:5]:
        for lot in client.get("/api/komissiya/lots", params={"customer_stir": c["customer_stir"]}).json()["lots"][:5]:
            rep = client.get(f"/api/komissiya/report/{lot['trade_id']}").json()
            txt = _json.dumps(rep, ensure_ascii=False)
            rows = d[d["trade_id"] == lot["trade_id"]]
            b_checks = {x.get("check") for sj in rows["signals_json"] for x in signals({"signals_json": sj})
                        if x.get("route") == "B" and x.get("check")}
            a_checks = {x.get("check") for sj in rows["signals_json"] for x in signals({"signals_json": sj})
                        if x.get("route") == "A" and x.get("check")}
            for bc in b_checks - a_checks:
                assert bc.replace(".", ",") not in txt and bc not in txt
            assert "pu" not in rep
            checked += 1
    assert checked > 0


def test_queue_includes_pu_tagged_items(client):
    j = client.get("/api/nazorat", params={"window": 0, "level": "ai", "limit": 20}).json()
    from api.pu import pu_stats

    if pu_stats()["top"] == 0:
        pytest.skip("no PU top lots")
    assert j["total"] > 0 and all(i["ai_tag"] and i["risk_level"] != "qizil" for i in j["items"])
    f = client.get("/api/nazorat", params={"window": 0, "level": "flagged", "limit": 500}).json()["items"]
    seen_ai = False
    for i in f:  # red first, then AI-tagged
        if i["ai_tag"]:
            seen_ai = True
        elif seen_ai:
            assert i["risk_level"] != "qizil"
    assert f[0]["risk_level"] == "qizil" or f[0]["ai_tag"]


def test_vm653_refs_and_unknown_key_fallback(client, red_lot):
    from api.service import signal_text
    from api.i18n import set_current

    j = client.get(f"/api/lots/{red_lot['trade_id']}", params={"lang": "ru"}).json()
    assert all("vm653" in x for x in j["reason_items"])
    # unknown keys (e.g. new route-B keys) fall back to the model's Uzbek text instead of failing
    set_current("en")
    assert signal_text({"key": "some_future_key", "route": "B", "text": "Matn"}, {}) == "Matn"
    set_current("uz")


def test_pair_history_uses_only_earlier_lots(client):
    from api.pairs import pair_history, pair_index

    ix = pair_index()
    cand = [t for t in ix.winner if t in ix.runner and t in ix.dt]
    if not cand:
        pytest.skip("no protocol lots with winner and runner-up")
    checked = 0
    for tid in sorted(cand, key=lambda t: ix.dt[t], reverse=True)[:40]:
        ph = pair_history(tid)
        if not ph["available"]:
            continue
        t0 = ix.dt[tid]
        a, b = ix.winner[tid], ix.runner[tid]
        for it in ph["items"]:
            assert it["trade_id"] != tid
            assert ix.dt[it["trade_id"]] < t0  # strictly earlier: no look-ahead
            assert it["trade_id"] in ix.trades_of[a] and it["trade_id"] in ix.trades_of[b]
        expected = sum(1 for t in (ix.trades_of[a] & ix.trades_of[b]) if t != tid and t in ix.dt and ix.dt[t] < t0)
        assert ph["count"] == expected
        checked += 1
    assert checked > 0


def test_commission_bid_facts_are_neutral(client):
    import json as _json

    cust = client.get("/api/komissiya/customers").json()["customers"]
    if not cust:
        pytest.skip("no pre-contract lots")
    lot = client.get("/api/komissiya/lots", params={"customer_stir": cust[0]["customer_stir"]}).json()["lots"][0]
    rep = client.get(f"/api/komissiya/report/{lot['trade_id']}").json()
    assert set(rep["pair"]) <= {"available", "count"}  # fact only: no who-won squares, no reserve counts
    txt = _json.dumps(rep, ensure_ascii=False)
    for forbidden in ("risk_score", "risk_level", "decorative_signal", '"route": "B"', "customer_supplier"):
        assert forbidden not in txt


def test_commission_referral_goes_to_top_of_queue(client, review_tmp):
    """'Raqobat qo'mitasiga murojaat' puts the lot first in /nazorat (any score/window) and is audit-logged."""
    cust = client.get("/api/komissiya/customers").json()["customers"]
    if not cust:
        pytest.skip("no pre-contract lots")
    lots_ = client.get("/api/komissiya/lots", params={"customer_stir": cust[-1]["customer_stir"]}).json()["lots"]
    tid = lots_[-1]["trade_id"]
    r = client.post(f"/api/komissiya/action/{tid}", json={"action": "refer", "comment": "test"})
    assert r.status_code == 200
    q = client.get("/api/nazorat", params={"window": 14, "level": "flagged", "limit": 5}).json()
    assert q["items"][0]["trade_id"] == tid and q["items"][0]["from_commission"] is True
    assert q["kpis"]["from_commission"] >= 1
    only = client.get("/api/nazorat", params={"window": 0, "level": "commission"}).json()
    assert only["total"] >= 1 and all(i["from_commission"] for i in only["items"])
    audit = client.get("/api/review").json()["audit"]
    assert audit[0]["trade_id"] == tid and audit[0]["action"] == "commission"
    # once the Committee closes it, it leaves the top slot
    client.post(f"/api/review/{tid}", json={"actor": "Inspektor 3", "status": "asossiz", "reason": "test"})
    q2 = client.get("/api/nazorat", params={"window": 0, "level": "commission"}).json()
    assert all(i["trade_id"] != tid for i in q2["items"])


# ---------------------------------------------------------------- model v2: 100-point indicator system
def test_points_table_endpoint(client):
    r = client.get("/api/model/indicators")
    assert r.status_code == 200
    j = r.json()
    items = {x["key"]: x for x in j["items"]}
    assert items, "no indicators"
    # every indicator carries fixed points; 0-point ones are observed-only
    assert all(isinstance(x["points"], int) and 0 <= x["points"] <= 100 for x in items.values())
    assert all(x["observed_only"] == (x["points"] == 0) for x in items.values())
    assert 90 <= j["total_points"] <= 101  # 100 x weight / sum(weights), rounded per indicator
    if "refusal_ring" in items:
        assert items["refusal_ring"]["route"] == "A" and "№25" in items["refusal_ring"]["vm653"]
    # point-carrying indicators first, most points first
    pts = [x["points"] for x in j["items"]]
    assert pts == sorted(pts, reverse=True)
    for lang in ("ru", "en"):
        jl = client.get("/api/model/indicators", params={"lang": lang}).json()
        assert jl["rule"] != j["rule"] and jl["score_label"] != j["score_label"]


def test_lot_points_and_verdict(client, red_lot):
    j = client.get(f"/api/lots/{red_lot['trade_id']}", params={"deal_id": red_lot["deal_id"]}).json()
    assert j["red_threshold"] is None
    pointed = [x for x in j["reason_items"] if not x["observed_only"]]
    assert len(pointed) >= 2 and j["n_indicators"] >= 2  # qizil = at least 2 point-carrying indicators
    assert all(x["points"] > 0 for x in pointed)
    assert sum(x["points"] for x in pointed) == j["risk_score"]
    assert f"{j['n_indicators']} ta indikator" in j["verdict"] and "ball ≥" not in j["verdict"]
    case = j["recommendation"]["case"]
    assert case.endswith("_pre") == j["pre_contract"]
    for lang in ("ru", "en"):
        jl = client.get(f"/api/lots/{red_lot['trade_id']}", params={"deal_id": red_lot["deal_id"], "lang": lang}).json()
        assert all(x["check"] for x in jl["reason_items"] if x["key"])
        assert "ta indikator" not in jl["verdict"]


def test_english_decimal_point(client, red_lot):
    j = client.get(f"/api/lots/{red_lot['trade_id']}", params={"deal_id": red_lot["deal_id"], "lang": "en"}).json()
    import re

    assert not any(re.search(r"\d,\d", x["text"]) for x in j["reason_items"])


def test_overview_amount_from_totals(client):
    from api.store import totals

    t = totals()
    if not t:
        pytest.skip("totals.json absent")
    j = client.get("/api/stats/overview").json()
    assert j["total_amount"] == pytest.approx(float(t["contract_amount_total"]))


# ---------------------------------------------------------------- synthetic integration scenario
def test_scenario_integration(client):
    r = client.get("/api/scenario/integration")
    if r.status_code == 404:
        pytest.skip("synthetic_integration.json absent")
    assert r.status_code == 200
    j = r.json()
    assert j["synthetic"] is True and "SINTETIK" in j["label"]
    lvl = j["results"]["o'rta"]
    for ds in ("faqat_ochiq_data", "integratsiya_bilan"):
        for m in ("pr_auc", "recall_at_k"):
            v = lvl[ds][m]
            assert v["min"] <= v["mean"] <= v["max"]


def test_synthetic_flags_never_on_real_lots(client, red_lot):
    """Synthetic links (founders, IP, e-signature…) must never appear on real lot cards or in the qizil list."""
    synth = ("same_founder", "relative_founders", "same_ip", "same_esign", "same_phone", "einvoice_link",
             "customs_link", "official_relative", "SF-")
    j = client.get(f"/api/lots/{red_lot['trade_id']}").text
    lst = client.get("/api/lots", params={"level": "qizil", "limit": 200}).text
    assert not any(s in j or s in lst for s in synth)


# ---------------------------------------------------------------- project status page (/holat)
def test_project_status(client):
    r = client.get("/api/status")
    assert r.status_code == 200
    j = r.json()
    for k in ("kpi", "models", "todo"):
        assert k in j, k
    assert isinstance(j["models"], list) and j["models"]
    assert isinstance(j["todo"], list) and j["todo"]
    assert "qonunbuzarlik aniqlandi" not in r.text
