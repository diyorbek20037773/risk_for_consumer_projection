"""Parser tests on the verified sample protocol (trade_id 525012)."""
from pathlib import Path

import pandas as pd
import pytest

from pipeline.protocols import clean_name, parse_pdf, to_num

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "raw" / "etender" / "_samples" / "protocol_525012.pdf"
CACHED = ROOT / "data" / "raw" / "etender" / "protocols" / "525012.pdf"


@pytest.fixture(scope="module")
def parsed():
    path = CACHED if CACHED.exists() else SAMPLE
    if not path.exists():
        pytest.skip("sample protocol PDF not available (data/raw is gitignored)")
    if path == SAMPLE:  # parse_pdf takes trade_id from the file name
        import shutil
        import tempfile

        tmp = Path(tempfile.mkdtemp()) / "525012.pdf"
        shutil.copyfile(SAMPLE, tmp)
        path = tmp
    return parse_pdf(path)


def _bid(parsed, needle):
    bids = pd.DataFrame(parsed["bids"])
    hit = bids[bids.bidder_name.str.contains(needle, regex=False)]
    assert len(hit) == 1, f"{needle}: {bids.bidder_name.tolist()}"
    return hit.iloc[0]


def test_helpers():
    assert to_num("9 642 857,14 UZS") == pytest.approx(9642857.14)
    assert to_num("10 800\n000,00") == pytest.approx(10800000.0)
    assert to_num("00,00 UZS") == 0.0
    assert to_num("O'ta olmagan") is None
    assert clean_name('"KOMMUNALTA\'MIRLOYIHA"\nMCHJ') == "KOMMUNALTA'MIRLOYIHA MCHJ"


def test_lot(parsed):
    lot = parsed["lot"]
    assert lot["parse_ok"], lot["parse_error"]
    assert lot["winner_stir"] == "202700198"
    assert lot["reserve_stir"] == "305508407"
    assert "TEXEXPERT" in lot["reserve_name"]
    assert lot["eval_method"] == "Ball usuli"
    assert lot["min_score"] == 60
    assert lot["start_amount"] == pytest.approx(11_000_000)
    assert lot["currency"] == "UZS"
    assert lot["protocol_datetime"] == pd.Timestamp("2026-12-02 10:09")


def test_bidders(parsed):
    assert len(parsed["bids"]) == 3

    k = _bid(parsed, "KOMMUNALTA'MIRLOYIHA")
    assert k.price_no_vat == pytest.approx(9642857.14)
    assert k.vat == pytest.approx(1157142.86)
    assert k.price_total == pytest.approx(10_800_000)
    assert k.final_score == pytest.approx(89.5)
    assert k.tech_score == pytest.approx(59.5)
    assert k.price_score == pytest.approx(30)
    assert k.is_winner and not k.is_reserve
    assert k["rank"] == 1
    assert k.qualified
    assert k.submitted_at == pd.Timestamp("2026-11-23 15:39")

    t = _bid(parsed, "TEXEXPERT")
    assert t.price_no_vat == pytest.approx(10_800_000)
    assert t.vat == pytest.approx(0)
    assert t.final_score == pytest.approx(85.58571)
    assert t.is_reserve and not t.is_winner
    assert t["rank"] == 2

    u = _bid(parsed, "TOSHKENT ARXITEKTURA")
    assert not u.qualified
    assert pd.isna(u["rank"])
    assert not u.is_winner and not u.is_reserve
    assert "лицензия" in u.disqualify_reason
    assert u.submitted_at == pd.Timestamp("2026-11-23 12:16")


def test_commission(parsed):
    com = pd.DataFrame(parsed["commission"])
    assert len(com) == 6
    assert (com.role == "Komissiya raisi").sum() == 1
    chair = com[com.role == "Komissiya raisi"].iloc[0]
    # Names of officials are personal data: check shape, not the value (repo is public)
    assert len(chair.full_name.split()) >= 3 and chair.full_name.isupper()
    assert chair.position == "Бош мухандис"
    assert chair.vote == "Rozi"
    # the secretary is listed in the commission but does not vote
    sec = com[com.role.str.contains("kotibi")].iloc[0]
    assert len(sec.full_name.split()) >= 3
    assert com.full_name.nunique() == 6
    assert pd.isna(sec.vote)
    assert com.vote.notna().sum() == 5


def test_tech_scores(parsed):
    tech = pd.DataFrame(parsed["tech"])
    assert sorted(tech.criterion_no.unique()) == [1, 2, 3, 4, 5]
    assert len(tech) == 15
    k = tech[tech.bidder_name.str.contains("KOMMUNALTA")]
    assert k.score.sum() == pytest.approx(85)  # 5 + 20 + 20 + 20 + 20 (raw, before weighting)
