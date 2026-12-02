"""Company registry lookup (legal address + registration date) via the public orginfo.uz search page.

  python -m scraper.registry targets      # build data/raw/registry/_targets.csv (legal-entity STIRs from protocols)
  python -m scraper.registry fetch        # 1 request per STIR, 2.5-3.5 s apart, cached, resumable
  python -m scraper.registry parse        # -> data/processed/registry.parquet

Rules: public search page only (allowed by robots.txt; /api/ and PDFs are disallowed and not used),
identified User-Agent, one request at a time, every response cached. Only legal entities (STIR starting
with 2 or 3) are looked up — individual entrepreneurs (personal data) are skipped on purpose.
"""
from __future__ import annotations

import argparse
import html
import re
import sys

import pandas as pd

from scraper.common import RAW, PoliteClient, get_logger

ROOT = RAW.parent.parent
OUT = RAW / "registry"
CACHE = OUT / "search"
TARGETS = OUT / "_targets.csv"
CARD = re.compile(r'<a href="(/\w+/organization/[^"]+)"[^>]*og-card.*?</a>', re.S)


def targets() -> None:
    sys.path.insert(0, str(ROOT))
    from ml.inn_profile import norm
    P = ROOT / "data" / "processed"
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    deals = pd.read_parquet(P / "etender_deals.parquet", columns=["winner_name", "winner_stir"])
    deals["firm"] = norm(deals.winner_name).to_numpy()
    stir = deals.dropna(subset=["winner_stir"]).drop_duplicates("firm").set_index("firm").winner_stir
    lots = pd.read_parquet(P / "protocol_lots.parquet")
    st = {stir.get(f) for f in set(norm(bids.bidder_name))} | set(lots.winner_stir.dropna()) | set(lots.reserve_stir.dropna())
    # customers of protocol lots too (VM-653 indicator 23: customer and bidder share an address)
    cust = pd.read_parquet(P / "etender_deals.parquet", columns=["trade_id", "customer_stir"])
    st |= set(cust[cust.trade_id.isin(lots.trade_id)].customer_stir.dropna().astype(str))
    st = sorted(s for s in st if isinstance(s, str) and s.isdigit() and len(s) == 9 and s[0] in "23")
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"stir": st}).to_csv(TARGETS, index=False)
    print("targets:", len(st))


def fetch(limit: int | None) -> None:
    log = get_logger("registry")
    cli = PoliteClient("https://orginfo.uz", delay=(2.5, 3.5), log=log)
    CACHE.mkdir(parents=True, exist_ok=True)
    todo = [s for s in pd.read_csv(TARGETS, dtype=str).stir if not (CACHE / f"{s}.html").exists()]
    if limit:
        todo = todo[:limit]
    log.info("registry fetch: %d to go", len(todo))
    for i, s in enumerate(todo, 1):
        r = cli.request("GET", "https://orginfo.uz/uz/search/all/", params={"q": s})
        (CACHE / f"{s}.html").write_text(r.text, encoding="utf-8")
        if i % 50 == 0:
            log.info("registry %d/%d", i, len(todo))
    log.info("registry fetch done")


def _clean(x: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def parse() -> None:
    rows = []
    for f in sorted(CACHE.glob("*.html")):
        s = f.stem
        t = f.read_text(encoding="utf-8", errors="ignore")
        for m in CARD.finditer(t):
            card = m.group(0)
            sp = re.search(r'rounded-5">\s*(\d{9})\s*<', card)
            if not sp or sp.group(1) != s:
                continue
            date = re.search(r'calendar\.svg[^>]*>\s*([0-9]{2}\.[0-9]{2}\.[0-9]{4})', card)
            name = re.search(r'<h6 class="card-title">(.*?)</h6>', card, re.S)
            addr = re.search(r'location\.svg[^>]*>(.*?)</p>', card, re.S)
            rows.append({"stir": s, "reg_date": pd.to_datetime(date.group(1), dayfirst=True) if date else pd.NaT,
                         "reg_name": _clean(name.group(1)) if name else None,
                         "address": _clean(addr.group(1)) if addr else None,
                         "org_path": m.group(1)})
            break
    d = pd.DataFrame(rows)
    if len(d):
        d["region"] = d.address.str.split(",").str[0].str.strip()
        d["address_key"] = (d.address.fillna("").str.lower().str.replace(r"[ʻʼ'‘’`\".,]", "", regex=True)
                            .str.replace(r"\s+", " ", regex=True).str.strip())
    d.to_parquet(ROOT / "data" / "processed" / "registry.parquet", index=False)
    n = len(list(CACHE.glob("*.html")))
    print(f"parsed {len(d)} / {n} cached; with address: {d.address.notna().sum() if len(d) else 0}; with date: {d.reg_date.notna().sum() if len(d) else 0}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["targets", "fetch", "parse"])
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    {"targets": targets, "fetch": lambda: fetch(a.limit), "parse": parse}[a.cmd]()


if __name__ == "__main__":
    main()
