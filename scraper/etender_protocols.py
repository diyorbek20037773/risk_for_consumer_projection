"""etender.uzex.uz main protocol ("Asosiy bayonnoma") PDF downloader.

Usage:
  python -m scraper.etender_protocols select
      Build data/raw/etender/protocols/_targets.csv (trade_id, group) from
      data/processed/etender_deals.parquet. No network access.
  python -m scraper.etender_protocols fetch [--limit N] [--retry-skipped]
      Download protocol PDFs for the targets, one request at a time, 4-5 s apart.
      Resumable: PDFs already in data/raw/etender/protocols/<trade_id>.pdf are skipped;
      trade_ids that returned a non-PDF are listed in _skipped.csv and not retried
      unless --retry-skipped is given.

Endpoint: POST https://apietender.uzex.uz/api/Protocol/DownloadPDF/
  body {"keyword": base64(RSA_PKCS1v15(str(trade_id))), "lang": 2}
The RSA public key is public (embedded in the etender.uzex.uz JS bundle); the
browser performs exactly the same encryption when a user clicks "Asosiy bayonnoma".

Politeness guard (stricter than the project default, server was slow earlier today):
  * exactly one request at a time, random 4-5 s pause between requests;
  * rolling median response time of the last 10 requests > 5 s, or 3 consecutive
    timeouts/5xx/429 -> pause 10 min, retry once; if still bad -> stop and log why;
  * HTTP 403 -> stop immediately.
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import random
import shutil
import statistics
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding

from scraper.common import RAW, ROOT, PoliteClient, get_logger

API = "https://apietender.uzex.uz"
ORIGIN = "https://etender.uzex.uz"
URL = f"{API}/api/Protocol/DownloadPDF/"
OUT = RAW / "etender" / "protocols"
TARGETS = OUT / "_targets.csv"
SKIPPED = OUT / "_skipped.csv"
STATE = OUT / "_state.json"
DEALS = ROOT / "data" / "processed" / "etender_deals.parquet"
SAMPLE_PDF = RAW / "etender" / "_samples" / "protocol_525012.pdf"

PUBLIC_KEY_PEM = b"""-----BEGIN PUBLIC KEY-----
MIGeMA0GCSqGSIb3DQEBAQUAA4GMADCBiAKBgH8lx9sqVlIPIPvXSzzMOM1a0QjQ
7oFbQKNntR4ckpa5pczfsLDDb0fzVz0FvImpgncTZLSJHAlaU4S/6EVmgPSgMm8n
6pjKBGKQKlKQ6AHgVK3aaZ95fvsXezIETlIfP2YITMhbtlwV2uUvqlwGc2xrBrsd
uscHPwmkfEiflDJ/AgMBAAE=
-----END PUBLIC KEY-----
"""

ANCHORS = [525012, 525415]  # always included (manually verified lots)
N_SUSPICIOUS = 2500
N_CONTROL = 500
DELAY = (4.0, 5.0)
TIMEOUT = 30.0
SLOW_MEDIAN_S = 5.0
COOLDOWN_S = 600
INTERLEAVE = 5  # one control lot after every 5 suspicious lots

_pubkey = serialization.load_pem_public_key(PUBLIC_KEY_PEM)


def keyword(trade_id: int) -> str:
    return base64.b64encode(_pubkey.encrypt(str(trade_id).encode(), padding.PKCS1v15())).decode()


def pdf_path(trade_id: int) -> Path:
    return OUT / f"{trade_id}.pdf"


# --------------------------------------------------------------------- select
def select() -> None:
    import pandas as pd

    d = pd.read_parquet(DEALS).drop_duplicates("trade_id")
    base = d[(d.protocol_date >= "2025-12-01") & (d.currency == "Сум") & d.n_participants.isin([2, 3])]
    sus = base[base.price_drop < 0.01].sort_values("protocol_date", ascending=False).head(N_SUSPICIOUS)
    ctl_pool = base[base.price_drop >= 0.05]
    ctl = ctl_pool.sample(n=min(N_CONTROL, len(ctl_pool)), random_state=42)

    rows = [(t, "anchor") for t in ANCHORS]
    seen = set(ANCHORS)
    s_ids = [int(t) for t in sus.trade_id if t not in seen]
    c_ids = [int(t) for t in ctl.trade_id if t not in seen]
    # interleave: 5 suspicious, 1 control, ... so that a partial run stays balanced
    si = ci = 0
    while si < len(s_ids) or ci < len(c_ids):
        for _ in range(INTERLEAVE):
            if si < len(s_ids):
                rows.append((s_ids[si], "suspicious"))
                si += 1
        if ci < len(c_ids):
            rows.append((c_ids[ci], "control"))
            ci += 1

    OUT.mkdir(parents=True, exist_ok=True)
    with TARGETS.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trade_id", "group"])
        w.writerows(rows)
    print(f"base pool (>=2025-12-01, UZS, 2-3 participants): {len(base)}")
    print(f"suspicious pool (price_drop<0.01): {(base.price_drop < 0.01).sum()} -> taken {len(s_ids)}")
    print(f"control pool (price_drop>=0.05): {len(ctl_pool)} -> sampled {len(c_ids)}")
    print(f"anchors: {len(ANCHORS)}; total targets: {len(rows)} -> {TARGETS}")


# ---------------------------------------------------------------------- fetch
class StopRun(Exception):
    pass


def _load_targets() -> list[tuple[int, str]]:
    with TARGETS.open(encoding="utf-8") as f:
        return [(int(r["trade_id"]), r["group"]) for r in csv.DictReader(f)]


def _load_skipped() -> set[int]:
    if not SKIPPED.exists():
        return set()
    with SKIPPED.open(encoding="utf-8") as f:
        return {int(r["trade_id"]) for r in csv.DictReader(f)}


def _record_skip(trade_id: int, reason: str) -> None:
    new = not SKIPPED.exists()
    with SKIPPED.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["trade_id", "reason", "at"])
        w.writerow([trade_id, reason, datetime.now().isoformat(timespec="seconds")])


def fetch(limit: int | None, retry_skipped: bool, strict: bool = False) -> None:
    log = get_logger("etender_protocols")
    OUT.mkdir(parents=True, exist_ok=True)
    if not TARGETS.exists():
        raise SystemExit("run `select` first")
    # the anchor sample was downloaded manually during discovery -> reuse, never refetch
    if SAMPLE_PDF.exists() and not pdf_path(525012).exists():
        shutil.copyfile(SAMPLE_PDF, pdf_path(525012))

    skipped = set() if retry_skipped else _load_skipped()
    todo = [(t, g) for t, g in _load_targets() if not pdf_path(t).exists() and t not in skipped]
    if limit:
        todo = todo[:limit]
    log.info("fetch start: %d to download (limit=%s, strict=%s)", len(todo), limit, strict)

    cli = PoliteClient(ORIGIN, delay=DELAY, log=log)
    cli.client.timeout = httpx.Timeout(TIMEOUT)
    times: deque[float] = deque(maxlen=10)
    consec_bad = 0
    in_probation = False  # True right after a cool-down: next bad signal stops the run
    stats = {"ok": 0, "skipped": 0, "bad": 0}
    t_run = time.monotonic()

    def cool_down(why: str) -> None:
        nonlocal in_probation, consec_bad
        if strict:  # --strict: no cool-down, stop at the first alarm
            raise StopRun(f"strict mode: {why}")
        if in_probation:
            raise StopRun(f"still unhealthy after cool-down: {why}")
        log.warning("guard tripped (%s) -> pausing %d s, then retrying once", why, COOLDOWN_S)
        time.sleep(COOLDOWN_S)
        times.clear()
        consec_bad = 0
        in_probation = True

    i = 0
    try:
        while i < len(todo):
            trade_id, group = todo[i]
            cli._wait()
            t0 = time.monotonic()
            r = None
            err = None
            try:
                r = cli.client.post(URL, json={"keyword": keyword(trade_id), "lang": 2})
            except httpx.HTTPError as e:
                err = f"{type(e).__name__}: {e}"
            dt = time.monotonic() - t0
            cli._last = time.monotonic()

            if r is not None and r.status_code == 403:
                raise StopRun(f"HTTP 403 on trade_id={trade_id} (not bypassing)")

            transient = err is not None or r.status_code == 429 or r.status_code >= 500
            if transient:
                consec_bad += 1
                stats["bad"] += 1
                log.warning("trade_id=%s %s (%.1fs) consecutive_bad=%d",
                            trade_id, err or f"HTTP {r.status_code}", dt, consec_bad)
                if strict and r is not None and r.status_code == 429:
                    raise StopRun(f"strict mode: HTTP 429 on trade_id={trade_id}")
                if strict and consec_bad >= 2:
                    cool_down(f"{consec_bad} consecutive timeouts/5xx")
                if in_probation:
                    raise StopRun(f"request failed right after cool-down: {err or r.status_code}")
                if consec_bad >= 3:
                    cool_down(f"{consec_bad} consecutive timeouts/5xx")
                continue  # retry the same trade_id after the normal pause

            consec_bad = 0
            times.append(dt)
            body = r.content
            if r.status_code == 200 and body[:4] == b"%PDF":
                tmp = pdf_path(trade_id).with_suffix(".tmp")
                tmp.write_bytes(body)
                tmp.replace(pdf_path(trade_id))
                stats["ok"] += 1
                log.info("trade_id=%s group=%s ok %d bytes %.2fs [%d/%d]",
                         trade_id, group, len(body), dt, i + 1, len(todo))
            else:
                reason = f"HTTP {r.status_code}, {len(body)} bytes, starts {body[:60]!r}"
                _record_skip(trade_id, reason)
                stats["skipped"] += 1
                log.warning("trade_id=%s not a PDF: %s", trade_id, reason)
            i += 1

            if in_probation:
                if dt > SLOW_MEDIAN_S:
                    raise StopRun(f"first request after cool-down took {dt:.1f}s")
                in_probation = False
                log.info("server healthy again after cool-down")
            med = statistics.median(times)
            if len(times) >= 10 and med > SLOW_MEDIAN_S:
                cool_down(f"median response {med:.1f}s over last 10")

            if i % 25 == 0:
                el = time.monotonic() - t_run
                log.info("progress %d/%d ok=%d skipped=%d median=%.2fs elapsed=%.0fs (%.1f s/lot) eta=%.0f min",
                         i, len(todo), stats["ok"], stats["skipped"], med, el, el / i,
                         (len(todo) - i) * el / i / 60)
    except StopRun as e:
        log.error("STOPPING RUN: %s", e)
    except KeyboardInterrupt:
        log.warning("interrupted by user")
    finally:
        el = time.monotonic() - t_run
        state = {
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "processed": i, "planned": len(todo), **stats,
            "elapsed_s": round(el, 1),
            "s_per_lot": round(el / i, 2) if i else None,
            "median_response_s": round(statistics.median(times), 3) if times else None,
            "cached_pdfs": len(list(OUT.glob("*.pdf"))),
        }
        STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")
        log.info("fetch end: %s", state)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    f = sub.add_parser("fetch")
    f.add_argument("--limit", type=int, default=None)
    f.add_argument("--retry-skipped", action="store_true")
    f.add_argument("--strict", action="store_true",
                   help="stop (no 10-min cool-down) on 429, 2 consecutive timeouts/5xx or median > 5 s")
    a = ap.parse_args()
    if a.cmd == "select":
        select()
    else:
        fetch(a.limit, a.retry_skipped, a.strict)


if __name__ == "__main__":
    main()
