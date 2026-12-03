"""Captioned demo video of the Risk app (partner build) with title cards -> MP4.

  python scripts/demo_video.py [BASE]   -> docs/friend_app/final/Risk_demo.mp4 (+ .webm)

Uses system Chrome via Playwright; demo mask ON; captions are overlaid in the page (Uzbek).
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://46.8.194.107:8090").rstrip("/")
OUT = Path(__file__).resolve().parents[1] / "docs" / "friend_app" / "final"
INIT = "localStorage.setItem('risk.demoMask','1');"

CARD = """<html><body style="margin:0;height:100vh;display:flex;flex-direction:column;justify-content:center;
align-items:flex-start;padding:0 140px;box-sizing:border-box;background:linear-gradient(135deg,#0E2A47,#12385E);
font-family:Montserrat,Segoe UI,Arial,sans-serif;color:#EEF5FA">
<div style="font-size:26px;letter-spacing:2px;color:#5FD8C1;font-weight:700">{tag}</div>
<div style="font-size:96px;font-weight:800;margin:18px 0 10px">{title}</div>
<div style="font-size:36px;line-height:1.4;color:#C9DAE8;max-width:1250px">{sub}</div></body></html>"""

CAPTION_JS = """(t) => { let d = document.getElementById('__cap');
 if (!d) { d = document.createElement('div'); d.id='__cap'; document.body.appendChild(d); }
 d.textContent = t;
 Object.assign(d.style, {position:'fixed', left:'50%', bottom:'28px', transform:'translateX(-50%)', zIndex:2147483647,
  background:'rgba(14,42,71,0.92)', color:'#fff', padding:'14px 28px', borderRadius:'999px',
  font:'600 24px Segoe UI, Arial, sans-serif', boxShadow:'0 8px 24px rgba(0,0,0,.25)', maxWidth:'1400px',
  textAlign:'center'}); }"""

STEPS = [
    ("/", "1 · Bosh sahifa: bugungi bayonnomalar, navbat va real ma'lumotli xarita", 6, 3),
    ("/navbat", "2 · Navbat: shartnoma tuzilgunga qadar ko'rib chiqiladigan ishlar", 5, 2),
    ("/lot/26110012524346", "3 · 46 ball: 96 lotlik paketda zaxira g'olib doim bir firma, narx ≥ 99%", 5, 5),
    ("/lot/24110012363105", "4 · 78 ball: g'olib va zaxira reyestrda bog'langan — umumiy ta'sischi, rahbar, manzil", 6, 5),
    ("/agent", "5 · AI agent: bayonnoma → reyestr → solishtirish → navbat (qayta o'ynatish)", 7, 4),
    ("/lot/26120012525366", "6 · Agent tekshirgan lot: topilgan bog'lanish, dalil va manba", 5, 3),
    ("/tarmoq", "7 · Tarmoq: kim kim bilan qatnashadi va lotni kimga uzatadi", 8, 0),
    ("/tarmoq?view=halqalar", "8 · Halqalar: doim yutqazadigan juftliklar, jamoalar, rad etish zanjirlari", 6, 1),
]


def settle(page, t):
    try:
        page.wait_for_load_state("networkidle", timeout=25000)
    except Exception:
        pass
    time.sleep(t)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / "_vid"
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        ctx = b.new_context(viewport={"width": 1600, "height": 900}, record_video_dir=str(tmp),
                            record_video_size={"width": 1600, "height": 900})
        ctx.add_init_script(INIT)
        page = ctx.new_page()
        page.set_content(CARD.format(tag="AI COMPETITION &amp; CONSUMER PROTECTION CHALLENGE 2026 · AI-10", title="Risk",
                                     sub="Davlat xaridlarida til biriktirish va affillanganlik signallari — shartnomadan oldin. "
                                         "Jamoa NeoTech."))
        time.sleep(4)
        for path, cap, wait, scrolls in STEPS:
            page.goto(BASE + path)
            settle(page, 1.0)
            page.evaluate(CAPTION_JS, cap)
            time.sleep(wait)
            for _ in range(scrolls):
                page.mouse.wheel(0, 450)
                time.sleep(1.4)
                page.evaluate(CAPTION_JS, cap)
        page.set_content(CARD.format(tag="SIGNAL, AYBLOV EMAS", title="Rahmat",
                                     sub="Qarorni inson qiladi · demo: 46.8.194.107:8090 · "
                                         "github.com/diyorbek20037773/risk_for_consumer_projection"))
        time.sleep(4)
        ctx.close()
        b.close()
    vid = sorted(tmp.glob("*.webm"), key=lambda f: f.stat().st_mtime)[-1]
    webm = OUT / "Risk_demo.webm"
    shutil.move(str(vid), webm)
    shutil.rmtree(tmp, ignore_errors=True)
    mp4 = OUT / "Risk_demo.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(webm), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "veryfast", str(mp4)], check=True)
    print("saved", mp4, round(mp4.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
