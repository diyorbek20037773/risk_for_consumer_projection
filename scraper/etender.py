"""etender.uzex.uz scraper.

Usage:
  python -m scraper.etender deals [--page-size 100] [--max-pages N]
      Crawl the completed-deals list (POST /api/common/DealsList) into
      data/raw/etender/deals/rows_<from>.json. Resumable: cached pages are skipped.

Later subcommands (step 3): criteria (participants), protocol (main protocol PDF).
"""
from __future__ import annotations

import argparse

from scraper.common import RAW, PoliteClient, cached_json, get_logger

API = "https://apietender.uzex.uz"
ORIGIN = "https://etender.uzex.uz"
OUT = RAW / "etender"


def crawl_deals(page_size: int, max_pages: int | None) -> None:
    log = get_logger("etender_deals")
    cli = PoliteClient(ORIGIN, log=log)

    def fetch_rows(start: int) -> list:
        # API range is [From, To): To is exclusive. Rows may repeat (server-side join) -> dedupe in pipeline.
        body = {"From": start, "To": start + page_size, "System_Id": 0}
        return cli.request("POST", f"{API}/api/common/DealsList", json=body).json()

    first = cached_json(OUT / "deals" / f"rows_{1:07d}.json", lambda: fetch_rows(1))
    total = first[0]["total_count"] if first else 0
    n_pages = -(-total // page_size)
    if max_pages:
        n_pages = min(n_pages, max_pages)
    log.info("total_count=%s page_size=%s pages=%s", total, page_size, n_pages)

    for p in range(1, n_pages):
        start = p * page_size + 1
        rows = cached_json(OUT / "deals" / f"rows_{start:07d}.json", lambda s=start: fetch_rows(s))
        if p % 25 == 0:
            log.info("page %d/%d (from=%d) rows=%d", p + 1, n_pages, start, len(rows))
        if not rows:
            log.info("empty page at from=%d — stopping", start)
            break
    log.info("done")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("deals")
    d.add_argument("--page-size", type=int, default=100)
    d.add_argument("--max-pages", type=int, default=None)
    a = ap.parse_args()
    if a.cmd == "deals":
        crawl_deals(a.page_size, a.max_pages)


if __name__ == "__main__":
    main()
