"""Region mapping + map endpoints. Skips if data files are missing."""
import pytest

from api.store import resolve

if resolve("lot_scores") is None or resolve("icppa_lots") is None:
    pytest.skip("lot_scores / icppa_lots not available", allow_module_level=True)

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from api.regions import NAMES, district_key  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_district_key_port():
    assert district_key("Andijon sh.") == "andijon#city"
    assert district_key("Chilonzor tumani") == "chilonzor"
    assert district_key("Qo‘rg‘ontepa tumani") == "qorgontepa"


def test_regions_all_14_and_unmapped(client):
    j = client.get("/api/regions").json()
    assert set(j["regions"]) == set(NAMES)
    assert len(j["regions"]) == 14
    assert "total" in j["unmapped"]
    total = sum(r["total"] for r in j["regions"].values()) + j["unmapped"]["total"]
    lots = client.get("/api/lots", params={"limit": 1}).json()["total"]
    assert total == lots
    assert j["unmatched_region_names"] == []
    for r in j["regions"].values():
        assert 0 <= r["red_share"] <= 1


def test_regions_languages(client):
    ru = client.get("/api/regions", params={"lang": "ru"}).json()
    assert ru["regions"]["karakalpakstan"]["name"] == "Республика Каракалпакстан"


def test_lots_region_filter(client):
    j = client.get("/api/regions").json()
    code = max(j["regions"], key=lambda k: j["regions"][k]["total"])
    n = client.get("/api/lots", params={"region": code, "limit": 1}).json()["total"]
    assert n == j["regions"][code]["total"]
    un = client.get("/api/lots", params={"region": "unmapped", "limit": 1}).json()["total"]
    assert un == j["unmapped"]["total"]


def test_districts(client):
    r = client.get("/api/regions/tashkent-city/districts")
    assert r.status_code == 200
    j = r.json()
    assert j["districts"] and all(-90 <= d["lat"] <= 90 and 50 <= d["lng"] <= 80 for d in j["districts"])
    assert client.get("/api/regions/nowhere/districts").status_code == 404
