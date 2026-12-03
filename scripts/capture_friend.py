"""Final screenshots + golden-path demo video of the partner app (demo mask ON).

  python scripts/capture_friend.py shots [--commission LOT]
  python scripts/capture_friend.py video [--commission LOT]
Output: docs/friend_app/final/*.png and demo_friend.webm (local, gitignored).
"""
import argparse
import shutil
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://46.8.194.107:8090"
OUT = Path(__file__).resolve().parents[1] / "docs" / "friend_app" / "final"
INIT = "localStorage.setItem('risk.demoMask','1');"
HIGH, REG, GROUP = "26110012524346", "24110012363105", "R01"
AGENT_LOT = "26120012525366"


def settle(page, t=3.0):
    try:
        page.wait_for_load_state("networkidle", timeout=25000)
    except Exception:
        pass
    time.sleep(t)


def pages(commission):
    p = [("01_bosh", "/"), ("02_navbat", "/navbat"), ("03_lot_paket", f"/lot/{HIGH}"),
         ("04_lot_reyestr", f"/lot/{REG}"), ("05_tarmoq", "/tarmoq"), ("06_halqalar", "/tarmoq?view=halqalar"),
         ("07_halqa_R01", f"/guruh/{GROUP}"), ("08_agent", "/agent"), ("09_lot_agent", f"/lot/{AGENT_LOT}")]
    if commission:
        p.append(("07_komissiya", f"/lot/{commission}"))
    return p


def shots(pw, commission):
    OUT.mkdir(parents=True, exist_ok=True)
    b = pw.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1.25)
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    for name, path in pages(commission):
        page.goto(BASE + path)
        settle(page, 5 if "tarmoq" in path or path == "/" else 3)
        page.screenshot(path=str(OUT / f"{name}.png"))
        if name.startswith("03") or name.startswith("04"):
            page.screenshot(path=str(OUT / f"{name}_full.png"), full_page=True)
        print("saved", name)
    b.close()


def video(pw, commission):
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / "_video"
    b = pw.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": 1600, "height": 900}, record_video_dir=str(tmp),
                        record_video_size={"width": 1600, "height": 900})
    ctx.add_init_script(INIT)
    page = ctx.new_page()

    def go(path, wait, scroll=0, step=450):
        page.goto(BASE + path)
        settle(page, 1.0)
        time.sleep(wait)
        for _ in range(scroll):
            page.mouse.wheel(0, step)
            time.sleep(1.4)

    go("/", 6, 3)
    go("/navbat", 5, 2)
    go(f"/lot/{HIGH}", 5, 6)
    go(f"/lot/{REG}", 5, 6)
    go("/agent", 7, 4)
    go(f"/lot/{AGENT_LOT}", 5, 4)
    go("/tarmoq", 9, 0)
    go("/tarmoq?view=halqalar", 6, 1)
    go(f"/guruh/{GROUP}", 5, 2)
    if commission:
        go(f"/lot/{commission}", 5, 3)
    ctx.close()
    b.close()
    vids = sorted(tmp.glob("*.webm"), key=lambda f: f.stat().st_mtime)
    if vids:
        shutil.move(str(vids[-1]), OUT / "demo_friend.webm")
        print("saved", OUT / "demo_friend.webm")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["shots", "video"])
    ap.add_argument("--commission", default=None)
    a = ap.parse_args()
    with sync_playwright() as pw:
        (shots if a.mode == "shots" else video)(pw, a.commission)
