"""Explore the partner app (read-only): collect nav links, page text and screenshots.

  python scripts/explore_friend.py [BASE]   -> docs/friend_app/*.png + pages.json (local, gitignored)
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://46.8.194.107:8090").rstrip("/")
OUT = Path(__file__).resolve().parents[1] / "docs" / "friend_app"
OUT.mkdir(parents=True, exist_ok=True)


def settle(page, t=3.0):
    try:
        page.wait_for_load_state("networkidle", timeout=20000)
    except Exception:
        pass
    time.sleep(t)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1.25)
    page = ctx.new_page()
    api_calls = []
    page.on("request", lambda r: api_calls.append(r.url) if "/api/" in r.url else None)
    page.goto(BASE + "/")
    settle(page, 4)
    links = page.eval_on_selector_all("a[href]", "els => [...new Set(els.map(e => e.getAttribute('href')))]")
    internal = [l for l in links if l and l.startswith("/") and not l.startswith("//")]
    pages = {}
    seen = []
    for href in ["/"] + internal:
        path = href.split("#")[0] or "/"
        if path in seen or len(seen) >= 25:
            continue
        seen.append(path)
        page.goto(BASE + path)
        settle(page, 3)
        name = "".join(c if c.isalnum() or c in "_-" else "_" for c in (path.strip("/").replace("/", "_") or "home"))[:40]
        page.screenshot(path=str(OUT / f"{len(seen):02d}_{name}.png"))
        txt = page.inner_text("body")
        pages[path] = {"title": page.title(), "text": txt[:6000]}
        print(path, len(txt))
    (OUT / "pages.json").write_text(json.dumps({"links": internal, "pages": pages,
                                                "api_calls": sorted(set(api_calls))[:200]}, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    b.close()
