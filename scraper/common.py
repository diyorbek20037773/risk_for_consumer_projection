"""Polite HTTP client with on-disk cache, shared by all scrapers.

Rules (see CLAUDE.md): public data only, 1-2 s delay, identified User-Agent,
never fetch the same resource twice (cache in data/raw/).
"""
from __future__ import annotations

import json
import logging
import random
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
LOGS = ROOT / "logs"
USER_AGENT = "TenderScanAI-NeoTech/0.1 (hackathon research)"


def get_logger(name: str) -> logging.Logger:
    LOGS.mkdir(exist_ok=True)
    log = logging.getLogger(name)
    if not log.handlers:
        log.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        fh = logging.FileHandler(LOGS / f"{name}.log", encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        log.addHandler(fh)
        log.addHandler(sh)
    return log


class PoliteClient:
    def __init__(self, origin: str, delay: tuple[float, float] = (1.0, 2.0), log: logging.Logger | None = None):
        self.delay = delay
        self.log = log or get_logger("scraper")
        self.client = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Origin": origin, "Referer": origin + "/"},
            timeout=60,
        )
        self._last = 0.0

    def _wait(self) -> None:
        pause = random.uniform(*self.delay) - (time.monotonic() - self._last)
        if pause > 0:
            time.sleep(pause)

    def request(self, method: str, url: str, **kw) -> httpx.Response:
        backoff = 2.0
        for attempt in range(6):
            self._wait()
            try:
                r = self.client.request(method, url, **kw)
            except httpx.HTTPError as e:
                self.log.warning("network error %s (attempt %d): %s", url, attempt, e)
                r = None
            self._last = time.monotonic()
            if r is not None and r.status_code < 400:
                return r
            code = r.status_code if r is not None else "ERR"
            if code == 403:
                raise RuntimeError(f"403 Forbidden on {url} — stopping (do not bypass).")
            self.log.warning("HTTP %s on %s, backing off %.0fs", code, url, backoff)
            time.sleep(backoff)
            backoff *= 2
        raise RuntimeError(f"giving up on {url}")


def cached_json(path: Path, fetch) -> object:
    """Return JSON from cache, or call fetch() -> obj and store it."""
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    obj = fetch()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return obj
