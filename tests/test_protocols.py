"""Parser tests on the verified sample protocol (trade_id 525012)."""
from pathlib import Path

import pandas as pd
import pytest

from pipeline.protocols import _qty, clean_name, parse_pdf, requirement_type, to_num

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


def test_requirement_type():
    assert requirement_type("Шартнома тузиш учун қонуний ҳуқуққа эгалик.") == "legal_capacity"
    assert requirement_type("Солиқлар ва йиғимларни тўлаш бўйича муддати ўтган қарздорликнинг мавжуд эмаслиги.")         == "tax_debt"
    # preferential tax regime disclosure / audited financial statements mention tax but are not tax debt
    assert requirement_type("Имтиёзли солиқ режимидаги молиявий операцияларни амалга оширишда") == "other"
    assert requirement_type("Финансовая отчетность* (засвидетельственая налоговыми органами)") == "other"
    assert requirement_type("Soliqlar va yig'imlarni to'lash bo'yicha muddati o'tgan qarzdorlikning yo'qligi")         == "tax_debt"
    assert requirement_type("Insofsiz ijrochilarning yagona reestrida qayd etilmaganligi") == "unscrupulous_register"
    assert requirement_type("Тегишли лицензия мавжудлиги") == "license"
    assert requirement_type("Коррупция кўринишларига йўл қўймаслик бўйича ариза") == "other"


def test_qty():
    assert _qty(",05") == pytest.approx(0.05)
    assert _qty("1,00") == 1.0
    assert _qty("1 245,50") == pytest.approx(1245.5)


def test_qualification(parsed):
    q = pd.DataFrame(parsed["qual"])
    assert len(q) == 18  # 6 requirement blocks x 3 bidders
    blocks = q.drop_duplicates("requirement_no").set_index("requirement_no")
    assert list(blocks.index) == [1, 2, 3, 4, 5, 6]
    assert blocks.requirement_type.tolist() == ["resources", "legal_capacity", "tax_debt", "bankruptcy",
                                                "unscrupulous_register", "mib_court_debt"]
    assert blocks.requirement_text.notna().all()
    assert (q.groupby("requirement_no").bidder_name.nunique() == 3).all()
    assert set(q.result) == {"Muvofiq", "Nomuvofiq"}
    assert (q.passed == (q.result == "Muvofiq")).all()
    assert (q.eval_type == "Ekspert").all()
    # bidder names join with protocol_bids
    assert set(q.bidder_name) == {b["bidder_name"] for b in parsed["bids"]}

    inst = q[q.bidder_name.str.contains("TOSHKENT ARXITEKTURA", regex=False)].set_index("requirement_no")
    assert len(inst) == 6
    assert inst.loc[[1, 2], "result"].tolist() == ["Nomuvofiq", "Nomuvofiq"]
    assert not inst.loc[[1, 2], "passed"].any()
    assert inst.loc[[1, 2], "reason"].str.contains("лицензия").all()
    assert inst.loc[[3, 4, 5, 6], "passed"].all()
    assert inst.loc[[3, 4, 5, 6], "reason"].isna().all()

    checks = q[q.requirement_type.isin(["tax_debt", "bankruptcy", "unscrupulous_register", "mib_court_debt"])]
    assert len(checks) == 12 and checks.passed.all()
    assert q[~q.bidder_name.str.contains("TOSHKENT ARXITEKTURA", regex=False)].passed.all()


def test_products(parsed):
    p = pd.DataFrame(parsed["products"])
    assert len(p) == 1
    line = p.iloc[0]
    assert line.line_no == 1
    assert line.quantity == 1.0
    assert line.unit_price == pytest.approx(11_000_000)
    assert line.start_amount == pytest.approx(11_000_000)
    assert line.currency == "UZS"
    assert line.product_name and line.details and line.unit
    assert line.product_code is None  # no classifier code printed in this PDF
    assert p.start_amount.sum() == pytest.approx(parsed["lot"]["start_amount"])


def test_extras_status(parsed):
    ex = parsed["extras"]
    assert ex["qual_ok"] and ex["products_ok"] and ex["products_sum_match"]
    assert ex["n_requirements"] == 6 and ex["n_qual_rows"] == 18 and ex["n_product_lines"] == 1
    assert ex["qual_error"] is None and ex["products_error"] is None
