"""xarid.icppa.uz (national procurement information portal) scraper.

Usage:
  python -m scraper.icppa lots --start 2025-12-01 --end 2026-12-01 \
      --types TENDER BEST_OFFER SIMPLIFIED_LOW_VALUE_PURCHASE AUCTION

Writes data/raw/icppa/lots/<type>/page_<n>.json. Resumable via cache.
Attribution: any use of these materials must link to https://xarid.icppa.uz
"""
from __future__ import annotations

import argparse

from scraper.common import RAW, PoliteClient, cached_json, get_logger

API = "https://xarid.icppa.uz/api/v1"
ORIGIN = "https://xarid.icppa.uz"
OUT = RAW / "icppa"
DEFAULT_TYPES = ["TENDER", "BEST_OFFER", "SIMPLIFIED_LOW_VALUE_PURCHASE", "AUCTION"]


def crawl_lots(types: list[str], start: str, end: str, size: int) -> None:
    log = get_logger("icppa_lots")
    cli = PoliteClient(ORIGIN, log=log)
    for pt in types:
        body = {"purchaseType": pt, "startDate": start, "endDate": end}
        folder = OUT / "lots" / f"{pt}_{start}_{end}"

        def fetch(page: int) -> dict:
            params = {"page": page, "size": size, "sort": "lotId,asc"}
            return cli.request("POST", f"{API}/lot/searchlots", params=params, json=body).json()

        first = cached_json(folder / f"page_{0:05d}.json", lambda: fetch(0))
        total = first.get("totalElements", 0)
        n_pages = -(-total // size)
        log.info("%s: totalElements=%s pages=%s", pt, total, n_pages)
        for p in range(1, n_pages):
            page = cached_json(folder / f"page_{p:05d}.json", lambda p=p: fetch(p))
            if p % 25 == 0:
                log.info("%s page %d/%d rows=%d", pt, p + 1, n_pages, len(page.get("content", [])))
            if not page.get("content"):
                log.info("%s: empty page %d — stopping", pt, p)
                break
    log.info("done")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("lots")
    l.add_argument("--start", default="2025-12-01")
    l.add_argument("--end", default="2026-12-01")
    l.add_argument("--types", nargs="+", default=DEFAULT_TYPES)
    l.add_argument("--size", type=int, default=100)
    a = ap.parse_args()
    if a.cmd == "lots":
        crawl_lots(a.types, a.start, a.end, a.size)


if __name__ == "__main__":
    main()
