"""Screenshots (and an optional golden-path demo video) of the running Risk app, for the presentation.

  python scripts/screenshots.py                 # -> docs/screenshots/*.png  (app must run on :8080)
  python scripts/screenshots.py --video         # -> docs/screenshots/demo.webm (golden path, ~70 s)

Uses the system Chrome through Playwright (no browser download). Mask (pseudonymisation) stays ON.
"""
from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots"
BASE = "http://localhost:8080"
DEMO_LOT = (ROOT / "data" / "demo" / "demo_lot.txt").read_text().strip()
PAGES = [
    ("01_overview", "/"),
    ("02_nazorat", "/nazorat"),
    ("03_lot_card", f"/lots/{DEMO_LOT}"),
    ("04_tarmoq", "/tarmoq"),
    ("05_guruhlar", "/guruhlar"),
    ("06_komissiya", "/komissiya"),
    ("07_xarita", "/xarita"),
    ("08_tahlil", "/tahlil"),
    ("09_holat", "/holat"),
    ("10_ssenariy", "/ssenariy"),
    ("11_haqida", "/haqida"),
]


def settle(page, extra: float = 2.5) -> None:
    try:
        page.wait_for_load_state("networkidle", timeout=20000)
    except Exception:
        pass
    time.sleep(extra)


def shots(p) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    browser = p.chromium.launch(channel="chrome", headless=True)
    ctx = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1.25)
    ctx.add_init_script("localStorage.setItem('risk.mask','1'); localStorage.setItem('risk.theme','light');")
    page = ctx.new_page()
    for name, path in PAGES:
        page.goto(BASE + path)
        settle(page, 4.0 if "tarmoq" in path or "xarita" in path else 2.5)
        page.screenshot(path=str(OUT / f"{name}.png"))
        if name in ("09_holat", "03_lot_card"):
            page.screenshot(path=str(OUT / f"{name}_full.png"), full_page=True)
        print("saved", name)
    browser.close()


def video(p) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / "_video"
    browser = p.chromium.launch(channel="chrome", headless=True)
    ctx = browser.new_context(viewport={"width": 1600, "height": 900}, record_video_dir=str(tmp),
                              record_video_size={"width": 1600, "height": 900})
    ctx.add_init_script("localStorage.setItem('risk.mask','1'); localStorage.setItem('risk.theme','light');")
    page = ctx.new_page()

    def go(path, wait=4.0, scroll=0):
        page.goto(BASE + path)
        settle(page, 1.0)
        time.sleep(wait)
        for _ in range(scroll):
            page.mouse.wheel(0, 500)
            time.sleep(1.2)

    go("/", 5, 2)                       # overview
    go("/nazorat", 5, 2)                # today's queue
    go(f"/lots/{DEMO_LOT}", 5, 5)       # lot card: points table, reasons, checks, VM-653
    go("/tarmoq", 8, 0)                 # network
    go("/guruhlar", 4, 1)               # refusal-ring groups
    go("/komissiya", 5, 2)              # commission view
    go("/holat", 4, 8)                  # project status (MVP)
    go("/ssenariy", 5, 2)               # SYNTHETIC scenario
    ctx.close()
    browser.close()
    vids = sorted(tmp.glob("*.webm"), key=lambda f: f.stat().st_mtime)
    if vids:
        shutil.move(str(vids[-1]), OUT / "demo.webm")
        print("saved", OUT / "demo.webm")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", action="store_true")
    a = ap.parse_args()
    with sync_playwright() as p:
        video(p) if a.video else shots(p)
