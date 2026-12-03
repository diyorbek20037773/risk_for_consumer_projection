"""Professional ~2-minute captioned demo video of the live Risk app -> MP4 (1920x1080, H.264, yuv420p).

  python scripts/demo_video_pro.py                      # record every scene, assemble the full video
  python scripts/demo_video_pro.py --scenes home,tarmoq # re-record only these scenes, re-assemble
  python scripts/demo_video_pro.py --assemble           # only re-assemble from cached segments
  python scripts/demo_video_pro.py --list               # scene list with durations
  python scripts/demo_video_pro.py --base http://localhost:8080

Output: docs/friend_app/final/Risk_demo_pro.mp4, per-scene segments in docs/friend_app/final/segments/,
5 key stills (taken from the final MP4) in docs/friend_app/final/frames/.

Design
- Every scene is one entry in SCENES_V2 / SCENES_V1 (name, duration, route or card, chapter, steps); PLAYLIST
  picks and orders the scenes that make the video. Steps are a tiny DSL:
  cap(text) / spot(text, ...) / click(...) / red_ring() / scroll(y) / off() / wait(s) / mark(still_name).
  spot() finds the element by its visible text and climbs to the first ancestor at least min_w x min_h,
  so a new page usually needs only a new Scene entry plus its name in PLAYLIST.
- Captions/chapters are shown in the new Uzbek Latin alphabet via na() (o'->ö, g'->ğ, sh->ş, ch->ç).
- Each scene is recorded in its own Playwright context (system Chrome, 1600x900, demo mask ON), trimmed and
  encoded to an identical H.264 segment; the final video is an ffmpeg concat (stream copy). Route scenes open
  and close on a navy chapter veil, so cuts read as soft dips; cards are page.set_content HTML.
- Overlays (caption bar, fake cursor, spotlight ring, veil) are injected with page.evaluate.

Be gentle with the partner VPS: one browser, one tab, one page load per scene.
Wording rule: the app gives a signal ("tekshiruvga tavsiya etiladi"), never an accusation.
"""
import argparse
import base64
import io
import json
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tts_gemini  # noqa: E402  (voice-over of this video only; the Risk product uses no LLM)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "friend_app" / "final"
SEG = OUT / "segments"
FRAMES = OUT / "frames"
FINAL = OUT / "Risk_demo_pro.mp4"
QR = OUT / "qr_demo.png"
W, H = 1600, 900
CAPTION_TOP = H - 128          # spotlight rings are clipped above the caption bar
FPS = 25
INIT = "localStorage.setItem('risk.demoMask','1');"
FONTS = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&"
         "family=Manrope:wght@600;700;800&display=swap")
MISSED: list[str] = []

# ============================================================================================ overlays
OVERLAY_CSS = r"""
 #rk-cap{position:fixed;left:0;right:0;bottom:0;z-index:2147483600;display:flex;align-items:center;gap:26px;
   padding:22px 56px 24px;min-height:62px;background:rgba(14,42,71,.92);color:#fff;border-top:4px solid #12A48B;
   box-shadow:0 -10px 30px rgba(14,42,71,.25);transition:transform .6s cubic-bezier(.4,0,.2,1);transform:translateY(110%);
   font-family:Inter,'Segoe UI',Arial,sans-serif}
 #rk-cap.on{transform:translateY(0)}
 #rk-cap .ch{flex:none;font:800 16px/1 Manrope,Inter,sans-serif;letter-spacing:.16em;text-transform:uppercase;color:#6FE6CD;
   padding:10px 14px;border:2px solid #12A48B;border-radius:9px;background:rgba(18,164,139,.12)}
 #rk-cap .tx{font:600 31px/1.28 Inter,'Segoe UI',sans-serif;transition:opacity .3s}
 #rk-spot{position:fixed;z-index:2147483500;pointer-events:none;border:4px solid #12A48B;border-radius:18px;opacity:0;
   box-shadow:0 0 0 9999px rgba(14,42,71,.30),0 0 0 9px rgba(18,164,139,.22),0 0 34px rgba(18,164,139,.55);
   transition:left .8s cubic-bezier(.4,0,.2,1),top .8s cubic-bezier(.4,0,.2,1),width .8s cubic-bezier(.4,0,.2,1),
   height .8s cubic-bezier(.4,0,.2,1),opacity .5s,border-radius .5s,border-color .4s}
 #rk-spot.red{border-color:#E5484D;box-shadow:0 0 0 9999px rgba(14,42,71,.22),0 0 0 9px rgba(229,72,77,.22),0 0 34px rgba(229,72,77,.6)}
 #rk-cur{position:fixed;z-index:2147483550;width:24px;height:24px;margin:-12px 0 0 -12px;border-radius:50%;
   background:#fff;border:5px solid #12A48B;box-shadow:0 4px 16px rgba(14,42,71,.45);pointer-events:none;opacity:0;
   transition:left 1s cubic-bezier(.45,0,.2,1),top 1s cubic-bezier(.45,0,.2,1),opacity .4s,transform .15s}
 .rk-rip{position:fixed;z-index:2147483540;width:24px;height:24px;margin:-12px 0 0 -12px;border-radius:50%;
   border:4px solid #12A48B;pointer-events:none;animation:rkrip .7s ease-out forwards}
 @keyframes rkrip{from{transform:scale(1);opacity:1}to{transform:scale(3.6);opacity:0}}
 #rk-veil{position:fixed;inset:0;z-index:2147483640;pointer-events:none;opacity:1;transition:opacity .5s;
   background:radial-gradient(1200px 700px at 20% 10%,#1B4A78 0%,#0E2A47 55%,#0A1F36 100%);display:flex;
   flex-direction:column;align-items:center;justify-content:center;color:#fff}
 #rk-veil.off{opacity:0}
 #rk-veil .n{font:800 22px/1 Manrope,Inter,sans-serif;letter-spacing:.3em;color:#6FE6CD}
 #rk-veil .t{font:800 66px/1.1 Manrope,Inter,sans-serif;margin-top:18px}
 #rk-veil .bar{width:90px;height:5px;border-radius:3px;background:#12A48B;margin-top:26px}
"""

OVERLAY_JS = r"""([css, n, t]) => {
 if (!document.getElementById('rk-style')) {
   const st = document.createElement('style'); st.id = 'rk-style'; st.textContent = css; document.head.appendChild(st); }
 const mk = (id, html) => { let d = document.getElementById(id); if (d) return d;
   d = document.createElement('div'); d.id = id; d.innerHTML = html || ''; document.body.appendChild(d); return d; };
 mk('rk-spot'); mk('rk-cur'); mk('rk-cap', '<div class="ch"></div><div class="tx"></div>');
 const v = mk('rk-veil', '<div class="n"></div><div class="t"></div><div class="bar"></div>');
 if (n !== null) { v.querySelector('.n').textContent = n; v.querySelector('.t').textContent = t; }
}"""

CAPTION_JS = r"""([ch, tx]) => { const c = document.getElementById('rk-cap'); const t = c.querySelector('.tx');
 c.querySelector('.ch').textContent = ch;
 if (t.textContent === tx && c.classList.contains('on')) return;
 const was = c.classList.contains('on'); t.style.opacity = 0;
 setTimeout(() => { t.textContent = tx; t.style.opacity = 1; }, was ? 300 : 0); c.classList.add('on'); }"""

SPOT_JS = r"""([b, red, round]) => { const s = document.getElementById('rk-spot');
 if (!b) { s.style.opacity = 0; return; }
 s.classList.toggle('red', !!red); s.style.borderRadius = round ? '50%' : '18px';
 Object.assign(s.style, {left: b.x + 'px', top: b.y + 'px', width: b.width + 'px', height: b.height + 'px', opacity: 1}); }"""

CURSOR_JS = r"""([x, y, show]) => { const c = document.getElementById('rk-cur');
 c.style.left = x + 'px'; c.style.top = y + 'px'; c.style.opacity = show ? 1 : 0; }"""

CLICK_FX_JS = r"""([x, y]) => { const c = document.getElementById('rk-cur'); c.style.transform = 'scale(.7)';
 setTimeout(() => c.style.transform = '', 160);
 const r = document.createElement('div'); r.className = 'rk-rip'; r.style.left = x + 'px'; r.style.top = y + 'px';
 document.body.appendChild(r); setTimeout(() => r.remove(), 800); }"""

SCROLL_JS = r"""([y, ms]) => new Promise(res => { const y0 = window.scrollY;
 const y1 = Math.max(0, Math.min(y, document.documentElement.scrollHeight - window.innerHeight)); const t0 = performance.now();
 const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
 const step = now => { const k = Math.min(1, (now - t0) / ms); window.scrollTo(0, y0 + (y1 - y0) * ease(k));
   k < 1 ? requestAnimationFrame(step) : res(y1); }; requestAnimationFrame(step); })"""

# Element whose own text node contains `text` (nth match), climbed to the first ancestor >= minW x minH.
FINDER = r"""const __rkFind = (text, minW, minH, nth) => {
 const q = text.toLowerCase(), norm = s => s.replace(/\s+/g, ' ').toLowerCase();
 const ok = e => !e.closest('#rk-cap,#rk-veil,#rk-spot') && e.getClientRects().length;
 const els = [...document.querySelectorAll('body *')].filter(ok);
 // 1) own text node match (case-insensitive: the app uppercases some labels with CSS)
 let e = els.filter(x => [...x.childNodes].some(n => n.nodeType === 3 && norm(n.textContent).includes(q)))[nth || 0];
 // 2) text split across child spans: smallest element whose innerText contains it
 if (!e) { const any = els.filter(x => norm(x.innerText || '').includes(q));
   any.sort((a, b) => a.getBoundingClientRect().width * a.getBoundingClientRect().height -
                      b.getBoundingClientRect().width * b.getBoundingClientRect().height);
   e = any[0]; if (!e) return null; }
 while (e.parentElement && (e.getBoundingClientRect().width < minW || e.getBoundingClientRect().height < minH)) e = e.parentElement;
 return e; };"""

# Returns page coordinates (y includes scrollY).
FIND_JS = r"""([text, minW, minH, nth]) => { """ + FINDER + r"""
 const e = __rkFind(text, minW, minH, nth); if (!e) return null;
 const r = e.getBoundingClientRect(); return {x: r.x, y: r.y + window.scrollY, width: r.width, height: r.height}; }"""

# Smooth-scroll the element's own scroll container (drawer, panel) or the window so it lands `top` px from the top.
SCROLL_TO_JS = r"""([text, minW, minH, nth, top, ms]) => new Promise(res => { """ + FINDER + r"""
 const e = __rkFind(text, minW, minH, nth); if (!e) return res(0);
 let c = e.parentElement;
 while (c && c !== document.body && c !== document.documentElement) { const st = getComputedStyle(c);
   if (/(auto|scroll)/.test(st.overflowY) && c.scrollHeight > c.clientHeight + 4) break; c = c.parentElement; }
 const win = !c || c === document.body || c === document.documentElement;
 const want = win ? top : Math.max(c.getBoundingClientRect().top + 8, top);
 const get = () => win ? window.scrollY : c.scrollTop, set = v => win ? window.scrollTo(0, v) : (c.scrollTop = v);
 const y0 = get(), y1 = y0 + e.getBoundingClientRect().top - want, t0 = performance.now();
 const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
 const step = now => { const k = Math.min(1, (now - t0) / ms); set(y0 + (y1 - y0) * ease(k));
   k < 1 ? requestAnimationFrame(step) : res(1); }; requestAnimationFrame(step); })"""


def na(text: str) -> str:
    """Uzbek Latin -> new alphabet for on-screen text we write (o'->ö, g'->ğ, sh->ş, ch->ç).
    Apply only to Uzbek sentences (never to names, URLs or 'NeoTech')."""
    for ap in ("‘", "'", "ʻ", "’", "`"):
        text = (text.replace("o" + ap, "ö").replace("O" + ap, "Ö")
                    .replace("g" + ap, "ğ").replace("G" + ap, "Ğ"))
    for a, b in (("SH", "Ş"), ("Sh", "Ş"), ("sh", "ş"), ("CH", "Ç"), ("Ch", "Ç"), ("ch", "ç")):
        text = text.replace(a, b)
    return text


# ============================================================================================ cards
CARD_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{fonts}"><style>
html,body{{margin:0;height:100%;overflow:hidden}}
body{{color:#EEF5FA;font-family:Inter,'Segoe UI',Arial,sans-serif;
 background:radial-gradient(1300px 800px at 15% 0%,#1D5285 0%,#0E2A47 52%,#081A2E 100%)}}
.grid{{position:absolute;inset:0;opacity:.07;background-image:linear-gradient(#fff 1px,transparent 1px),
 linear-gradient(90deg,#fff 1px,transparent 1px);background-size:64px 64px}}
.glow{{position:absolute;width:760px;height:760px;right:-180px;bottom:-260px;border-radius:50%;
 background:radial-gradient(circle,rgba(18,164,139,.35),transparent 65%);animation:fl 9s ease-in-out infinite alternate}}
@keyframes fl{{from{{transform:translate(0,0)}}to{{transform:translate(-70px,-50px)}}}}
.wrap{{position:absolute;inset:0;padding:0 130px;display:flex;flex-direction:column;justify-content:center}}
.a{{opacity:0;transform:translateY(22px)}}
.go .a{{animation:up .9s cubic-bezier(.2,.7,.2,1) forwards}}
@keyframes up{{to{{opacity:1;transform:none}}}}
.M{{font-family:Manrope,Inter,sans-serif}}
.tag{{font:800 20px/1 Manrope,Inter,sans-serif;letter-spacing:.22em;color:#6FE6CD}}
.big{{font:800 150px/1 Manrope,Inter,sans-serif;letter-spacing:-.02em;margin:26px 0 8px;display:flex;align-items:center;gap:34px}}
.rule{{height:6px;width:140px;border-radius:3px;background:#12A48B;margin:26px 0 30px}}
.sub{{font:600 42px/1.35 Inter,sans-serif;color:#D5E4F0;max-width:1250px}}
.meta{{font:600 24px/1.4 Inter,sans-serif;color:#9FB8CE;margin-top:42px;letter-spacing:.03em}}
.stat{{display:flex;gap:80px;margin:34px 0 30px}}
.num{{font:800 108px/1 Manrope,Inter,sans-serif;color:#fff}}
.lbl{{font:600 27px/1.3 Inter,sans-serif;color:#B9CEE0;margin-top:12px}}
.p{{font:600 36px/1.4 Inter,sans-serif;color:#D5E4F0;max-width:1300px}}
.hl{{margin-top:38px;padding:26px 34px;border-left:8px solid #12A48B;background:rgba(18,164,139,.15);
 border-radius:0 16px 16px 0;font:800 44px/1.3 Manrope,Inter,sans-serif;color:#fff;max-width:1300px}}
.close{{display:flex;align-items:center;gap:80px}}
.qr{{background:#fff;padding:22px;border-radius:22px;box-shadow:0 20px 60px rgba(0,0,0,.35)}}
.qr img{{width:300px;height:300px;display:block;image-rendering:pixelated}}
.kv{{font:700 34px/1.5 Inter,sans-serif;color:#fff}} .kv span{{color:#6FE6CD}}
.motto{{font:800 48px/1.22 Manrope,Inter,sans-serif;color:#fff;margin:22px 0 30px}}
</style></head><body><div class="grid"></div><div class="glow"></div><div class="wrap">{body}</div></body></html>"""

LOGO_SVG = ("<svg width='124' height='136' viewBox='0 0 24 26' fill='none'><path d='M12 1.5 3 5v7.2c0 5.6 3.8 10.4 9 "
            "12.3 5.2-1.9 9-6.7 9-12.3V5l-9-3.5Z' stroke='#12A48B' stroke-width='2.2' stroke-linejoin='round'/>"
            "<path d='m8 12.8 2.8 2.8L16.3 10' stroke='#fff' stroke-width='2.4' stroke-linecap='round' "
            "stroke-linejoin='round'/></svg>")


def d_(s, css=""):  # animation delay (+ extra inline css)
    return f'style="animation-delay:{s}s;{css}"'


CARDS = {
    "title": f"""
<div class="tag a" {d_(.2)}>AI COMPETITION &amp; CONSUMER PROTECTION CHALLENGE 2026 · AI-10</div>
<div class="big a" {d_(.5)}>{LOGO_SVG}Risk</div>
<div class="rule a" {d_(.9)}></div>
<div class="sub a" {d_(1.2)}>{na("Davlat xaridlarida til biriktirish va affillanganlik signallari — shartnomadan oldin")}</div>
<div class="meta a" {d_(1.9)}>Jamoa NeoTech · AI-10 «{na("Tenderlarda til biriktirishni aniqlash")}»</div>""",
    "problem": f"""
<div class="tag a" {d_(.1)}>MUAMMO</div>
<div class="stat">
 <div class="a" {d_(.5)}><div class="num">28 304</div><div class="lbl">raqobatga zid harakat (2025)</div></div>
 <div class="a" {d_(.9)}><div class="num">16 135</div><div class="lbl">davlat xaridida</div></div>
</div>
<div class="p a" {d_(1.5)}>{na("Asosan shikoyatdan keyin topilgan. Jurnalist bitta lotni qo'lda tekshiradi.")}</div>
<div class="hl a" {d_(3.0)}>Risk AI agentlari — {na("har kuni, har bir lot, shartnomadan oldin.")}</div>
<div class="meta a" {d_(3.6, "font-size:19px;margin-top:28px")}>{na("Manba: Raqobatni rivojlantirish va iste'molchilar huquqlarini himoya qilish qo'mitasi")} (daryo.uz {na("orqali")})</div>""",
    "closing_vo": f"""
<div class="close">
 <div class="qr a" {d_(.3)}><img src="data:image/png;base64,{{qr}}"></div>
 <div>
  <div class="tag a" {d_(.5)}>SIGNAL, AYBLOV EMAS</div>
  <div class="motto a" {d_(.9)}>{na("Tekshiruvga tavsiya etiladi —")}<br>{na("qarorni inson qiladi")}</div>
  <div class="kv a" {d_(1.6, "font-size:28px")}><span>Demo:</span> 46.8.194.107:8090</div>
  <div class="kv a" {d_(2.0, "font-size:26px;white-space:nowrap")}><span>Kod:</span> github.com/diyorbek20037773/risk_for_consumer_projection</div>
  <div class="kv a" {d_(2.4, "font-size:26px;margin-top:8px")}><span>Jamoa:</span> NeoTech · AI-10</div>
 </div>
</div>""",
    "closing": f"""
<div class="close">
 <div class="qr a" {d_(.3)}><img src="data:image/png;base64,{{qr}}"></div>
 <div>
  <div class="tag a" {d_(.6)}>JONLI DEMO</div>
  <div class="kv a" {d_(.9, "margin-top:20px")}><span>Demo:</span> 46.8.194.107:8090</div>
  <div class="motto a" {d_(1.4)}>Signal, ayblov emas —<br>qarorni inson qiladi</div>
  <div class="kv a" {d_(2.0, "font-size:26px;white-space:nowrap")}><span>Kod:</span> github.com/diyorbek20037773/risk_for_consumer_projection</div>
  <div class="kv a" {d_(2.4, "font-size:26px;margin-top:8px")}><span>Jamoa:</span> NeoTech · AI-10</div>
 </div>
</div>""",
}


# ============================================================================================ step DSL
def cap(text):
    return {"op": "cap", "text": text}


def spot(text, min_w=0, min_h=0, nth=0, pad=10, also=(), scroll=None, cursor=(0.5, 0.5), hold=2.5, red=False,
         round_=False):
    """Ring the element found by visible `text` (union with `also`: [(text, min_w, min_h), ...]).
    scroll=N smooth-scrolls first so the box top lands N px below the viewport top."""
    return {"op": "spot", **locals()}


def click(role=None, name=None, text=None, wait_text=None, hold=0.6, exact=True):
    return {"op": "click", "role": role, "name": name, "text": text, "wait_text": wait_text, "hold": hold,
            "exact": exact}


def red_ring(hold=2.8, radius=58):
    """Ring the densest cluster of red ('tekshirishga arziydi') nodes on the graph canvas."""
    return {"op": "red_ring", "hold": hold, "radius": radius}


def scroll(y, ms=900):
    return {"op": "scroll", "y": y, "ms": ms}


def off():
    return {"op": "off"}


def wait(s):
    return {"op": "wait", "s": s}


def mark(name):
    """Remember this moment; assemble() saves the frame as frames/<name>.png."""
    return {"op": "mark", "name": name}


@dataclass
class Scene:
    name: str
    dur: float
    route: str | None = None              # app route; None -> card scene
    card: str | None = None               # key in CARDS
    ready: str = ""                       # visible text that proves the route rendered
    chapter: tuple[str, str] = ("", "")   # (number, title) for the veil and the caption pill
    steps: list = field(default_factory=list)
    clip: dict | None = None              # screen-recording clip instead of a live route (see render_clip)
    caption: str = ""                     # caption for clip scenes
    voice: str = ""                       # narration (standard Uzbek Latin, for TTS pronunciation)
    voice_lead: float = 0.9               # seconds from scene start to narration start


# ============================================================================================ scenes
SCENE_AGENT = Scene("agent", 10.5, "/agent", ready="Agent jurnali", chapter=("04", "AI agent jurnali"), steps=[
        cap("AI agent: bayonnomani o'qiydi → reyestrni tekshiradi → solishtiradi → navbatga qo'yadi"),
        spot("Tekshirilgan lotlar", 300, 100, also=[("Tekshiruvga tavsiya", 300, 100)], cursor=(0.2, 0.5), hold=1.1),
        off(),
        spot("KUZATISH", 900, 40, pad=12, also=[("NAVBAT QARORI", 900, 40)], scroll=150, cursor=None, hold=0.2),
        spot("KUZATISH", pad=0, hold=0) | {"ring": False},
        spot("NAVBAT QARORI", pad=0, hold=0) | {"ring": False},
        # re-measure: replay may still be growing the card when the ring was first placed
        spot("KUZATISH", 900, 40, pad=12, also=[("NAVBAT QARORI", 900, 40)], cursor=None, hold=0.6),
        mark("3_agent"),
    ])

# Captions are written in the current Latin script and converted with na() (new alphabet) when shown.
# Wording rule: signal, not accusation ("tekshiruvga tavsiya etiladi").
SCENES_V2 = [
    Scene("title", 10, card="title", steps=[wait(4.5), mark("1_title")]),
    Scene("problem", 9, card="problem"),
    Scene("home", 19, "/", ready="Xavfli lotlar ro‘yxati", chapter=("01", "Bosh sahifa"), steps=[
        cap("Bosh sahifa: g'olib va zaxira g'olib bir-biriga bog'liqmi — tizim bayonnoma va reyestrdan tekshiradi"),
        spot("Tizim bayonnoma va reestrdan", 1000, 0, pad=10, cursor=(0.5, 0.5), hold=1.6),
        cap("Ikki usul: reyestr bog'lanishi 21% vs 1%, yangi juftlik 24% vs 5% (jurnalist lotlari / oddiy lotlar)"),
        spot("Reestr bog‘lanishi", 600, 120, pad=8, also=[("Yangi juftlik", 600, 120), ("Ikkalasi birga", 250, 40)],
             cursor=(0.2, 0.35), hold=2.2),
        cap("Xarita: qizil — reyestr bog'lanishi, to'q sariq — yangi juftlik; o'ngda filtrli xavfli lotlar ro'yxati"),
        spot("O‘zbekiston bo‘yicha xavfli lotlar", 700, 400, pad=6, scroll=120, cursor=(0.55, 0.6), hold=1.6),
        spot("Ikkala usul", 900, 0, pad=8, cursor=(0.3, 0.5), hold=1.2),
        off(),
        cap("Qanday ishlaydi: bayonnoma → reyestr → bitimlar tarixi → solishtirish → xavf kartochkasi; agent har kuni"),
        spot("Qanday ishlaydi", 1200, 150, pad=8, scroll=150, cursor=(0.85, 0.35), hold=1.0),
    ]),
    Scene("drawer", 18, "/", ready="Xavfli lotlar ro‘yxati", chapter=("02", "Lot kartochkasi"), steps=[
        cap("Lot kartochkasi: Firma A va Firma B qaysi belgilarda mos — manzil, ta'sischi, rahbar"),
        click(text="Услуга по перевозке инертных материалов", exact=False, hold=0.9),
        spot("Bog‘lanish sxemasi", 520, 300, pad=6, cursor=(0.5, 0.4), hold=2.2),
        off(),
        cap("Moslik jadvali: qiymatlar ko'rsatilmaydi — faqat juftlik mosligi"),
        spot("Mosligi (juftlik)", 520, 300, pad=6, scroll=120, cursor=(0.9, 0.3), hold=2.0),
        off(),
        cap("Agent xulosasi va nimani tekshirish kerak — tekshiruvga tavsiya etiladi, ayblov emas"),
        spot("Agent xulosasi", 520, 150, pad=6, also=[("Nimani tekshirish kerak", 520, 150)], scroll=120,
             cursor=(0.3, 0.3), hold=1.0),
        mark("2_drawer"),
    ]),
    Scene("lot78", 13, "/lot/24110012363105", ready="Yuqori xavf", chapter=("03", "Reyestr bog'lanishi"), steps=[
        cap("Lot sahifasi: 78/100, yuqori xavf — xulosa va «kuchli signal» belgisi"),
        spot("Yuqori xavf", 600, 200, pad=6, cursor=(0.12, 0.45), hold=2.6),
        cap("To'rt signal oilasi: belgi faqat bog'liqlikda — reyestrda 3/5 maydon mos"),
        spot("reyestr: 3/5 maydon mos", 330, 100, pad=6, also=[("Narx", 330, 90)], cursor=None, hold=0.2),
        spot("reyestr: 3/5 maydon mos", 330, 100, pad=0, hold=1.4) | {"ring": False},
        off(),
        cap("Eng kuchli signal: g'olib va zaxira reyestrda bog'langan — umumiy ta'sischi, rahbar, manzil"),
        spot("Reyestr solishtiruvi", 1200, 380, pad=6, scroll=40, cursor=None, hold=0.2),
        spot("Ta’sischi", pad=0, cursor=(0.5, 0.5), hold=0) | {"ring": False},
        wait(0.8), mark("3_lot78_registry"),
    ]),
    SCENE_AGENT,
    # The user's own screen recording (role "Komissiya a'zosi"); the browser chrome (tabs, URL bar, profile) and
    # the "Activate Windows" watermark are cropped away. The source file stays local and is not committed.
    Scene("komissiya", 12, chapter=("05", "Komissiya a'zosi"),
          caption="Komissiya a'zosi: ovoz berishdan oldin ishtirokchilar haqida faktlar — narx va topshirish vaqti",
          clip={"src": "docs/video.mp4", "start": 50.9, "end": 61.4, "speed": 1.15,
                "crop": (1898, 804, 0, 108)}),       # w, h, x, y in source pixels (1920x1020 recording)
    Scene("tarmoq", 11, "/tarmoq", ready="Reestr juftligi", chapter=("06", "Tarmoq"), steps=[
        cap("Tarmoq reyestr juftligidan ochiladi: qizil chiziq — reyestr bog'lanishi, eng kuchli dalil"),
        red_ring(hold=2.6, radius=95),          # Firma A - Firma B registry edge (drawn on canvas)
        mark("4_network"),
        cap("Nega tekshirishga arziydi: reyestrda bog'liq — kuchli signal; yakuniy qarorni inson qiladi"),
        spot("Nega tekshirishga arziydi", 330, 120, pad=6, cursor=(0.3, 0.6), hold=2.0),
    ]),
    Scene("halqalar", 7, "/tarmoq?view=halqalar", ready="Doim yutqazadigan juftlik", chapter=("07", "Halqalar"), steps=[
        cap("Halqalar: qizil belgi — guruhda reyestrda bog'liq a'zolar bor"),
        spot("Guruh C05", 950, 45, pad=6, also=[("Guruh C28", 950, 45)], cursor=None, hold=0.2),
        spot("Reestrda bog‘liq", pad=0, hold=1.2) | {"ring": False},
        spot("Reestrda bog‘liq", pad=0, nth=2, hold=1.0) | {"ring": False},
    ]),
    Scene("umumiy", 8, "/umumiy", ready="Bizning tahlil sxemasi", chapter=("08", "Ma'lumot oqimi"), steps=[
        cap("Ma'lumot oqimi: 3 manba ishlayapti; ochiq manbalar navbatda qo'shiladi"),
        spot("Bizning tahlil sxemasi", 1200, 400, pad=6, scroll=90, cursor=None, hold=1.2),
        spot("registr.stat.uz", 200, 70, pad=8, also=[("license.gov.uz", 200, 70), ("shaffofqurilish.uz", 200, 70)],
             cursor=(0.5, 0.2), hold=1.0),
    ]),
    Scene("closing", 12, card="closing", steps=[wait(5), mark("5_closing")]),
]

# Scenes from the first build (kept so they can be put back into PLAYLIST quickly).
SCENES_V1 = [
    SCENE_AGENT,
        Scene("home_v1", 10, "/", ready="Bugun yangi bayonnomalar", chapter=("01", "Bosh sahifa"), steps=[
        cap("Bosh sahifa: bugungi bayonnomalar va tekshirishga arziydigan ishlar"),
        spot("Bugun yangi bayonnomalar", 300, 140, pad=10, also=[("Komissiyadan xabarlar", 300, 140)],
             cursor=(0.12, 0.5), hold=2.4),
        spot("Bugungi navbat — top 5", 300, 400, pad=8, cursor=(0.3, 0.25), hold=2.2),
        off(),
        spot("Avtomatik agent: bugun", pad=12, scroll=330, cursor=(0.15, 0.5), hold=1.0),
    ]),
    Scene("navbat", 9, "/navbat", ready="Bugungi navbat", chapter=("02", "Navbat"), steps=[
        cap("Navbat: shartnoma tuzilgunga qadar ko'rib chiqiladigan ishlar — ball va sabab bilan"),
        spot("Ko‘rib chiqish", 1000, 90, pad=4, cursor=(0.05, 0.5), hold=2.0),
        spot("Paket ichidagi qopqoq", pad=8, hold=1.6),
        spot("Shartnomagacha", 0, 40, pad=8, hold=1.0),
    ]),
    Scene("lot_paket", 12, "/lot/26110012524346", ready="LOT 26110012524346", chapter=("03", "Paketdagi lot"), steps=[
        cap("Paket: 107 lotdan 35 tasida zaxira g'olib doim bir firma va boshlang'ich narxga deyarli teng (≥99%) taklif"),
        spot("BALL SHKALASI", 150, 300, pad=6, cursor=(0.5, 0.3), hold=2.2),
        spot("Shu xaridning 35 ta lotida", 300, 40, pad=10, cursor=(0.1, 0.4), hold=3.2),
        cap("Har bir sabab VM-653 indikatoriga bog'langan, inspektorga birinchi qadam beriladi"),
        spot("BIRINCHI QADAM", 400, 60, pad=8, cursor=(0.2, 0.5), hold=1.0),
    ]),
    Scene("lot_reyestr_v1", 14, "/lot/24110012363105", ready="LOT 24110012363105",
          chapter=("04", "Reyestr bog'lanishi"), steps=[
        cap("Eng kuchli signal: g'olib va zaxira reyestrda bog'langan — umumiy ta'sischi, rahbar, manzil"),
        spot("BALL SHKALASI", 150, 300, pad=6, cursor=(0.5, 0.3), hold=2.4),
        spot("Nima qilish kerak", 1000, 90, pad=4, cursor=(0.25, 0.55), hold=2.8),
        off(),
        spot("Reyestr solishtiruvi", 1200, 380, pad=6, scroll=40, cursor=None, hold=0.2),
        spot("Ta’sischi", pad=0, cursor=(0.5, 0.5), hold=0) | {"ring": False},
        wait(1.0), mark("v1_lot78"),
    ]),
    Scene("agent_lot", 10, "/lot/26120012525366", ready="LOT 26120012525366",
          chapter=("06", "Agent tekshirgan lot"), steps=[
        cap("Agent tekshirgan lot: topilgan dalil va manba"),
        spot("Nima qilish kerak", 1000, 90, pad=4, cursor=(0.3, 0.55), hold=2.4),
        off(),
        spot("Agent: tekshirishga arziydi", 1200, 200, pad=6, scroll=40, cursor=None, hold=0.2),
        spot("Ball: bizning signallar", pad=0, hold=1.0) | {"ring": False},
    ]),
    Scene("tarmoq_v1", 12, "/tarmoq", ready="Tarmoq tahlili", chapter=("07", "Tarmoq"), steps=[
        cap("Tarmoq: lotni bir-biriga uzatadigan va doim birga qatnashadigan firmalar"),
        click(role="button", name="Signal", hold=0.1),
        spot("Eng muhim tugunlar va ularning hamkorlari", 900, 500, pad=0, scroll=95, cursor=None, hold=0.9)
        | {"ring": False},
        red_ring(hold=2.2),
        mark("v1_network"),
        spot("Ko‘rinishdagi tekshirishga arziydigan tugunlar", 330, 300, pad=6, cursor=(0.3, 0.3), hold=0.4, red=True),
    ]),
    Scene("halqalar_v1", 7.5, "/tarmoq?view=halqalar", ready="Doim yutqazadigan juftlik", chapter=("08", "Halqalar"), steps=[
        cap("Halqalar: doim birga qatnashadigan, biri doim yutqazadigan firmalar guruhi — tekshirish uchun"),
        click(text="Guruh P16", hold=0.8),
        spot("Grafda ko‘rsatish", 330, 520, pad=6, cursor=None, hold=0.2),
        spot("yutqazgan", pad=0, hold=1.0) | {"ring": False},
    ]),
]

# Product demo with Uzbek voice-over (Gemini TTS = only the voice of this video; the product uses no LLM).
# Scene length follows the narration; spotlights follow what the voice is saying.
SCENES_VO = [
    Scene("vo_umumiy", 14, "/umumiy", ready="Bizning tahlil sxemasi", chapter=("01", "Ma'lumot oqimi"),
          voice="Risk ochiq manbalardan ma'lumot oladi: etender bayonnomalari, orginfo ochiq reyestri va davlat "
                "xaridlari portali. Hammasi bitta tizimga yig'iladi.", steps=[
        cap("Ochiq manbalar: etender bayonnomalari, orginfo reyestri, davlat xaridlari portali — bitta tizimda"),
        spot("Bizning tahlil sxemasi", 1200, 400, pad=6, scroll=90, cursor=None, hold=1.6),
        spot("etender bayonnoma", 200, 70, nth=1, pad=8, cursor=(0.5, 0.3), hold=1.2),
        spot("orginfo reestr", 200, 70, nth=1, pad=8, cursor=(0.5, 0.3), hold=1.4),
        spot("Davlat xaridlari portali", 200, 70, pad=8, cursor=(0.5, 0.3), hold=1.6),
        spot("Bizning tahlil sxemasi", 1200, 400, pad=6, cursor=None, hold=1.0),
        mark("1_flow"),
    ]),
    Scene("vo_agent", 17.5, "/agent", ready="Agent jurnali", chapter=("02", "AI agent"),
          voice="AI agent har bir yangi bayonnomani o'qiydi, g'olib va zaxira g'olibni reyestrda tekshiradi, "
                "solishtiradi, ball qo'yadi va kerak bo'lsa lotni inspektor navbatiga qo'yadi. "
                "Har bir qadam jurnalga yoziladi.", steps=[
        cap("AI agent: bayonnoma → reyestr → solishtirish → ball → navbat; har bir qadam jurnalda"),
        spot("KUZATISH", 900, 40, pad=12, also=[("NAVBAT QARORI", 900, 40)], scroll=150, cursor=None, hold=0.2),
        spot("BAYONNOMANI O‘QISH", pad=0, hold=1.0) | {"ring": False},
        spot("REESTRDAN QIDIRISH", pad=0, hold=1.3) | {"ring": False},
        spot("BAHOLASH", pad=0, hold=1.0) | {"ring": False},
        spot("NAVBAT QARORI", pad=0, hold=0.6) | {"ring": False},
        spot("KUZATISH", 900, 40, pad=12, also=[("NAVBAT QARORI", 900, 40)], cursor=None, hold=0.6),
        mark("2_agent"),
        off(),
        spot("Tekshirilgan lotlar", 300, 100, also=[("Tekshiruvga tavsiya", 300, 100)], scroll=140,
             cursor=(0.2, 0.5), hold=1.0),
    ]),
    Scene("vo_home", 14, "/", ready="Xavfli lotlar ro‘yxati", chapter=("03", "Bosh sahifa"),
          voice="Bosh sahifada xavfli lotlar xaritada va ro'yxatda ko'rinadi. Filtrlar bilan kerakli signal "
                "turini tanlash mumkin.", steps=[
        cap("Xavfli lotlar xaritada va ro'yxatda; filtr bilan signal turini tanlash mumkin"),
        spot("O‘zbekiston bo‘yicha xavfli lotlar", 700, 400, pad=6, scroll=120, cursor=(0.55, 0.6), hold=1.0),
        spot("Xavfli lotlar ro‘yxati", 500, 400, pad=6, cursor=(0.4, 0.3), hold=1.0),
        spot("Ikkala usul", 900, 0, pad=8, cursor=(0.3, 0.5), hold=1.2),
        off(),
        spot("Bog‘liq firmalar", 600, 120, pad=8, also=[("Yangi juftlik", 600, 120)], scroll=150,
             cursor=(0.2, 0.35), hold=1.0),
    ]),
    Scene("vo_drawer", 16, "/", ready="Xavfli lotlar ro‘yxati", chapter=("04", "Lot kartochkasi"),
          voice="Lotni ochamiz. G'olib va zaxira g'olib qaysi belgilarda mos kelishi ko'rinadi: manzil, ta'sischi, "
                "rahbar yoki telefon. Agent nimani tekshirish kerakligini ham yozib beradi.", steps=[
        cap("Firma A va Firma B qaysi belgilarda mos: manzil, ta'sischi, rahbar, telefon"),
        click(text="Услуга по перевозке инертных материалов", exact=False, hold=0.5),
        spot("Bog‘lanish sxemasi", 520, 300, pad=6, cursor=(0.5, 0.4), hold=1.6),
        mark("3_drawer"),
        spot("Mosligi (juftlik)", 520, 300, pad=6, scroll=120, cursor=(0.9, 0.3), hold=1.6),
        cap("Agent nimani tekshirish kerakligini yozib beradi"),
        spot("Nimani tekshirish kerak", 520, 150, pad=6, scroll=200, cursor=(0.3, 0.4), hold=1.0),
    ]),
    Scene("vo_lot78", 12, "/lot/24110012363105", ready="Yuqori xavf", chapter=("05", "Ball va izoh"),
          voice="Har bir lotga noldan yuzgacha ball beriladi. Ball nima uchun qo'yilgani tushuntiriladi va "
                "VM-653 qarorining indikatoriga bog'lanadi.", steps=[
        cap("Har bir lotga 0–100 ball; izoh VM-653 indikatoriga bog'langan"),
        spot("Yuqori xavf", 600, 200, pad=6, cursor=(0.12, 0.45), hold=2.4),
        mark("4_lot78"),
        off(),
        spot("Asosiy sabablar", 1000, 150, pad=6, scroll=220, cursor=None, hold=0.2),
        spot("VM-653 · 8-indikator", pad=0, hold=2.0) | {"ring": False},
    ]),
    Scene("vo_tarmoq", 13, "/tarmoq", ready="Reestr juftligi", chapter=("06", "Tarmoq"),
          voice="Tarmoq tahlili qaysi firmalar bir-biri bilan bog'liqligini va birga qatnashishini ko'rsatadi. "
                "Reyestrda bog'liq halqalar alohida belgilanadi.", steps=[
        cap("Tarmoq: qaysi firmalar bog'liq va birga qatnashadi; reyestrda bog'liq halqalar belgilanadi"),
        red_ring(hold=1.6, radius=95),
        mark("5_network"),
        spot("Nega tekshirishga arziydi", 330, 120, pad=6, cursor=(0.3, 0.6), hold=1.0),
        off(),
        click(role="tab", name="Halqalar", exact=False, wait_text="Doim yutqazadigan juftlik", hold=0.6),
        spot("Guruh C05", 950, 45, pad=6, also=[("Guruh C28", 950, 45)], cursor=None, hold=0.2),
        spot("Reestrda bog‘liq", pad=0, hold=1.0) | {"ring": False},
    ]),
    Scene("vo_komissiya", 11, chapter=("07", "Komissiya a'zosi"), voice_lead=0.5,
          caption="Komissiya a'zosi: ovoz berishdan oldin ishtirokchilar haqida faktlar — narx va topshirish vaqti",
          voice="Xarid komissiyasi a'zosi ovoz berishdan oldin ishtirokchilar haqida faktlarni ko'radi: "
                "takliflar narxi va topshirish vaqti.",
          clip={"src": "docs/video.mp4", "start": 50.9, "end": 61.4, "speed": 1.0, "crop": (1898, 804, 0, 108)}),
    Scene("vo_closing", 9, card="closing_vo", voice_lead=0.6,
          voice="Risk hech kimni ayblamaydi. U faqat tekshiruvga tavsiya etiladigan signal beradi, qarorni inson qiladi.",
          steps=[wait(4), mark("6_closing")]),
]

LIBRARY = {s.name: s for s in SCENES_V1 + SCENES_V2 + SCENES_VO}
# The video, in order (~120 s). Swap names here to add / replace scenes.
PLAYLIST_V2 = ["title", "problem", "home", "drawer", "lot78", "agent", "komissiya", "tarmoq", "halqalar", "umumiy",
               "closing"]                       # captions only, 2:09
PLAYLIST = ["vo_umumiy", "vo_agent", "vo_home", "vo_drawer", "vo_lot78", "vo_tarmoq", "vo_komissiya", "vo_closing"]
SCENES = [LIBRARY[n] for n in PLAYLIST]


# ============================================================================================ recorder
class Recorder:
    def __init__(self, page, scene: Scene):
        self.page, self.scene = page, scene
        self.t_start = None
        self.marks = {}

    def ev(self, js, arg=None):
        return self.page.evaluate(js, arg)

    def overlay(self):
        self.ev(OVERLAY_JS, [OVERLAY_CSS, self.scene.chapter[0], na(self.scene.chapter[1])])

    def find(self, text, min_w=0, min_h=0, nth=0, pad=10):
        b = self.ev(FIND_JS, [text, min_w, min_h, nth])
        if not b:
            msg = f"{self.scene.name}: '{text}' not found"
            print("  !", msg)
            MISSED.append(msg)
            return None
        return {"x": b["x"] - pad, "y": b["y"] - pad, "width": b["width"] + 2 * pad, "height": b["height"] + 2 * pad}

    @staticmethod
    def union(bs):
        bs = [b for b in bs if b]
        if not bs:
            return None
        x0, y0 = min(b["x"] for b in bs), min(b["y"] for b in bs)
        x1, y1 = max(b["x"] + b["width"] for b in bs), max(b["y"] + b["height"] for b in bs)
        return {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}

    def viewport_box(self, b):
        sy = self.ev("window.scrollY")
        v = {**b, "y": b["y"] - sy}
        bottom = min(v["y"] + v["height"], CAPTION_TOP)        # never hide the ring under the caption bar
        v["height"] = max(20, bottom - v["y"])
        return v

    def cursor(self, x, y, show=True, wait_s=1.05):
        self.ev(CURSOR_JS, [x, y, show])
        time.sleep(wait_s)

    def ring(self, vb, red=False, round_=False):
        self.ev(SPOT_JS, [vb, red, round_])

    # ---- step handlers
    def do(self, s):
        op = s["op"]
        if op == "cap":
            self.ev(CAPTION_JS, [na(f"{self.scene.chapter[0]} · {self.scene.chapter[1]}"), na(s["text"])])
        elif op == "wait":
            time.sleep(s["s"])
        elif op == "off":
            self.ring(None)
        elif op == "mark":
            self.marks[s["name"]] = time.monotonic() - self.t_start
        elif op == "scroll":
            self.ev(SCROLL_JS, [s["y"], s["ms"]])
        elif op == "spot":
            if s["scroll"] is not None:
                self.ev(SCROLL_TO_JS, [s["text"], s["min_w"], s["min_h"], s["nth"], s["scroll"] + s["pad"], 1100])
                time.sleep(0.15)
            b = self.union([self.find(s["text"], s["min_w"], s["min_h"], s["nth"], s["pad"])] +
                           [self.find(t, w, h, 0, s["pad"]) for t, w, h in s["also"]])
            if b:
                vb = self.viewport_box(b)
                if s.get("ring", True):
                    self.ring(vb, s["red"], s["round_"])
                if s["cursor"]:
                    fx, fy = s["cursor"]
                    self.cursor(vb["x"] + vb["width"] * fx, vb["y"] + vb["height"] * fy)
            time.sleep(s["hold"])
        elif op == "click":
            loc = (self.page.get_by_role(s["role"], name=s["name"], exact=s["exact"]) if s["role"]
                   else self.page.get_by_text(s["text"], exact=s["exact"])).first
            try:
                loc.scroll_into_view_if_needed(timeout=5000)
                bb = loc.bounding_box()
                if bb:
                    x, y = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
                    self.cursor(x, y)
                    self.ev(CLICK_FX_JS, [x, y])
                loc.click(timeout=5000)
                if s["wait_text"]:
                    self.page.wait_for_function("t => document.body.innerText.includes(t)", arg=s["wait_text"],
                                                timeout=8000)
            except Exception as e:
                msg = f"{self.scene.name}: click {s['name'] or s['text']} failed ({type(e).__name__})"
                print("  !", msg)
                MISSED.append(msg)
            time.sleep(s["hold"])
        elif op == "red_ring":
            hit = self.red_cluster()
            if hit:
                r = s["radius"]
                self.ring({"x": hit[0] - r, "y": hit[1] - r, "width": 2 * r, "height": 2 * r}, red=True, round_=True)
                self.cursor(hit[0] + r * 0.75, hit[1] + r * 0.75)
            else:
                MISSED.append(f"{self.scene.name}: no red cluster on canvas")
            time.sleep(s["hold"])
        else:
            raise ValueError(op)

    def red_cluster(self):
        cv = self.page.locator("canvas").first.bounding_box()
        if not cv:
            return None
        y0, y1 = max(cv["y"], 70), min(cv["y"] + cv["height"], CAPTION_TOP - 40)
        clip = {"x": cv["x"], "y": y0, "width": cv["width"], "height": y1 - y0}
        self.ring(None)
        png = self.page.screenshot(clip=clip)
        a = np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(int)
        red = ((a[..., 0] > 200) & (a[..., 1] < 120) & (a[..., 2] < 120)).astype(np.int32)
        text = ((a[..., 0] < 70) & (a[..., 1] < 70) & (a[..., 2] < 90)).astype(np.int32)   # dark label glyphs
        if red.sum() < 50:
            return None
        k = 90

        def box_sum(m):
            ii = np.pad(m.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            return ii[k:, k:] - ii[:-k, k:] - ii[k:, :-k] + ii[:-k, :-k]
        dens = box_sum(red) - 4 * box_sum(text)        # red nodes, but away from overlapping labels
        dens[:30, :] = dens[-30:, :] = 0
        dens[:, :30] = dens[:, -30:] = 0
        y, x = np.unravel_index(int(dens.argmax()), dens.shape)
        return clip["x"] + x + k / 2, clip["y"] + y + k / 2


def record_scene(browser, scene: Scene, base: str):
    """Record one scene into its own webm; returns (webm path, trim start, marks)."""
    tmp = SEG / f"_tmp_{scene.name}"
    shutil.rmtree(tmp, ignore_errors=True)
    ctx = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(tmp),
                              record_video_size={"width": W, "height": H})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    t_page = time.monotonic()
    rec = Recorder(page, scene)
    if scene.card:
        body = CARDS[scene.card]
        if "{qr}" in body:
            body = body.replace("{qr}", base64.b64encode(QR.read_bytes()).decode())
        page.set_content(CARD_PAGE.format(fonts=FONTS, body=body), wait_until="load")
        page.evaluate("document.fonts.ready")
        time.sleep(0.3)
        rec.t_start = time.monotonic()
        page.evaluate("document.body.classList.add('go')")
    else:
        for attempt in range(3):              # the partner VPS occasionally resets a connection
            try:
                page.goto(base + scene.route, wait_until="commit")
                break
            except Exception as e:
                if attempt == 2:
                    raise
                print(f"  ! goto failed ({type(e).__name__}), retrying in 5 s")
                time.sleep(5)
        page.wait_for_selector("body", state="attached")
        try:
            rec.overlay()                       # navy chapter veil covers the SPA while it boots
        except Exception:
            page.wait_for_load_state("domcontentloaded")
            rec.overlay()
        page.wait_for_function("t => document.body.innerText.includes(t)", arg=scene.ready, timeout=30000)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        rec.overlay()                           # re-inject in case the SPA replaced body children
        page.evaluate("window.scrollTo(0,0)")
        time.sleep(0.6)
        rec.t_start = time.monotonic()
        time.sleep(0.9)                         # chapter title visible
        page.evaluate("document.getElementById('rk-veil').classList.add('off')")
        time.sleep(0.5)
    for step in scene.steps:
        rec.do(step)
    fade = 0 if scene.card else 0.55
    left = rec.t_start + scene.dur - fade - time.monotonic()
    if left < 0:
        print(f"  ! scene {scene.name} overran by {-left:.1f}s (steps are cut by the trim)")
    else:
        time.sleep(left)
    if not scene.card:                          # dip to navy for a soft cut
        page.evaluate("""() => { const v = document.getElementById('rk-veil');
          v.querySelector('.n').textContent=''; v.querySelector('.t').textContent=''; v.querySelector('.bar').style.opacity=0;
          v.classList.remove('off'); }""")
        time.sleep(fade + 0.2)
    else:
        time.sleep(0.2)
    ctx.close()
    webm = next(tmp.glob("*.webm"))
    return webm, rec.t_start - t_page, rec.marks


CLIP_W = 1840                             # clip width on the 1920x1080 canvas (centred above the caption bar)


def render_clip(browser, scene: Scene):
    """Compose a cropped screen-recording clip on the navy background with the standard caption bar."""
    c = scene.clip
    cw, ch, cx, cy = c["crop"]
    vw = CLIP_W
    vh = int(round(ch * vw / cw / 2) * 2)
    cap_top = round(CAPTION_TOP * 1080 / H)                  # caption bar top on the 1080p canvas
    vx, vy = (1920 - vw) // 2, max(16, (cap_top - vh) // 2)
    k = 1600 / 1920                                           # background is rendered at the 1600x900 viewport
    html = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{FONTS}">'
            f'<style>html,body{{margin:0;height:100%;overflow:hidden}}{OVERLAY_CSS}'
            f'body{{background:radial-gradient(1200px 700px at 20% 10%,#1B4A78 0%,#0E2A47 55%,#0A1F36 100%)}}'
            f'.frame{{position:fixed;left:{vx * k - 2}px;top:{vy * k - 2}px;width:{vw * k + 4}px;height:{vh * k + 4}px;'
            f'border-radius:6px;background:#12A48B;box-shadow:0 18px 50px rgba(0,0,0,.45)}}</style></head><body>'
            f'<div class="frame"></div><div id="rk-cap" class="on"><div class="ch">'
            f'{na(scene.chapter[0] + " · " + scene.chapter[1])}</div><div class="tx">{na(scene.caption)}</div></div>'
            f'</body></html>')
    page = browser.new_page(viewport={"width": W, "height": H})
    page.set_content(html, wait_until="load")
    page.evaluate("document.fonts.ready")
    time.sleep(0.3)
    bg = SEG / f"_{scene.name}_bg.png"
    page.screenshot(path=str(bg))
    page.close()
    sp = c.get("speed", 1.0)
    fade = 0.45
    vf = (f"[1:v]crop={cw}:{ch}:{cx}:{cy},setpts=(PTS-STARTPTS)*{sp},fps={FPS},scale={vw}:{vh}:flags=lanczos[v];"
          f"[0:v]scale=1920:1080:flags=lanczos,fps={FPS}[b];[b][v]overlay={vx}:{vy}:eof_action=repeat,"
          f"fade=t=in:st=0:d={fade}:color=0x0A1F36,fade=t=out:st={scene.dur - fade}:d={fade}:color=0x0A1F36,"
          f"format=yuv420p")
    mp4 = SEG / f"{scene.name}.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS),
                    "-i", str(bg), "-ss", f"{c['start']:.3f}", "-to", f"{c['end']:.3f}", "-i", str(ROOT / c["src"]),
                    "-filter_complex", vf, "-t", f"{scene.dur:.3f}", "-r", str(FPS), "-c:v", "libx264",
                    "-preset", "slow", "-crf", "20", "-profile:v", "high", "-video_track_timescale", "12800",
                    "-an", str(mp4)], check=True)
    (SEG / f"{scene.name}.json").write_text(json.dumps({"dur": scene.dur, "marks": {f"{scene.name}_clip": scene.dur * 0.6}}))
    bg.unlink(missing_ok=True)
    return mp4


def encode_segment(webm: Path, ss: float, scene: Scene, marks: dict):
    mp4 = SEG / f"{scene.name}.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", f"{ss:.3f}", "-i", str(webm),
                    "-t", f"{scene.dur:.3f}", "-vf", "tpad=stop_mode=clone:stop_duration=3,scale=1920:1080:flags=lanczos,format=yuv420p",
                    "-r", str(FPS), "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "high",
                    "-video_track_timescale", "12800", "-an", str(mp4)], check=True)
    (SEG / f"{scene.name}.json").write_text(json.dumps({"dur": scene.dur, "marks": marks}, indent=1))
    shutil.rmtree(webm.parent, ignore_errors=True)
    return mp4


def probe_duration(mp4: Path) -> float:
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(mp4)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            h, m, s = line.split("Duration:")[1].split(",")[0].strip().split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def speech_span(ff, wav: Path):
    """(start, end) of the narration inside a TTS wav. The model reads the style prefix aloud before the text,
    so speech starts after the first long pause (>= 0.55 s, ending 3.5-8 s in); trailing silence is dropped."""
    r = subprocess.run([ff, "-hide_banner", "-i", str(wav), "-af", "silencedetect=n=-40dB:d=0.35", "-f", "null", "-"],
                       capture_output=True, text=True)
    sil, cur = [], None
    for line in r.stderr.splitlines():
        if "silence_start:" in line:
            cur = float(line.split("silence_start:")[1].split()[0])
        elif "silence_end:" in line and cur is not None:
            sil.append((cur, float(line.split("silence_end:")[1].split()[0])))
            cur = None
    total = tts_gemini.duration(wav)
    start = next((e - 0.08 for st, e in sil if e - st >= 0.55 and 3.5 <= e <= 8.0), 0.0)
    end = cur if cur is not None else total               # an open silence at the end of the file
    return start, end


def build_narration(ff) -> Path:
    """One narration track aligned to the scene segments (each voice starts voice_lead s into its scene)."""
    parts = []
    for sc in SCENES:
        d = probe_duration(SEG / f"{sc.name}.mp4")
        out = SEG / f"_a_{sc.name}.wav"
        if sc.voice:
            wav = tts_gemini.synth(sc.voice)
            st, en = speech_span(ff, wav)
            speech = en - st
            ok = sc.voice_lead + speech <= d - 0.3
            print(f"  voice {sc.name:13s} {speech:5.2f}s ({len(sc.voice.split()) / speech:.1f} w/s) in {d:5.2f}s scene"
                  f"{'' if ok else '  !! does not fit'}")
            lead = int(sc.voice_lead * 1000)
            subprocess.run([ff, "-y", "-loglevel", "error", "-ss", f"{st:.3f}", "-to", f"{en:.3f}", "-i", str(wav),
                            "-af", f"aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={lead}|{lead},apad",
                            "-t", f"{d:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out)], check=True)
        else:
            subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                            "-t", f"{d:.3f}", "-c:a", "pcm_s16le", str(out)], check=True)
        parts.append(out)
    lst = SEG / "audio.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    full = SEG / "_narration.wav"
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    str(full)], check=True)
    for p in parts:
        p.unlink()
    return full


def assemble():
    missing = [s.name for s in SCENES if not (SEG / f"{s.name}.mp4").exists()]
    if missing:
        sys.exit(f"missing segments: {', '.join(missing)} -> record them with --scenes {','.join(missing)}")
    lst = SEG / "concat.txt"
    lst.write_text("".join(f"file '{(SEG / (s.name + '.mp4')).as_posix()}'\n" for s in SCENES))
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    video = SEG / "_video.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(video)], check=True)
    if any(sc.voice for sc in SCENES):
        narration = build_narration(ff)
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(video), "-i", str(narration), "-map", "0:v",
                        "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
                        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(FINAL)], check=True)
        video.unlink()
    else:
        video.replace(FINAL)
    FRAMES.mkdir(parents=True, exist_ok=True)
    for old in FRAMES.glob("*.png"):
        old.unlink()
    t = 0.0
    print("\nscene timeline:")
    for s in SCENES:
        seg = SEG / f"{s.name}.mp4"
        dur = probe_duration(seg)
        meta = json.loads((SEG / f"{s.name}.json").read_text())
        print(f"  {t:6.1f}-{t + dur:6.1f}s  {s.name}")
        for name, off_s in meta["marks"].items():
            subprocess.run([ff, "-y", "-loglevel", "error", "-ss", f"{t + off_s:.2f}", "-i", str(FINAL),
                            "-frames:v", "1", str(FRAMES / f"{name}.png")], check=True)
        t += dur
    print(f"saved {FINAL}  {FINAL.stat().st_size / 1e6:.1f} MB  {probe_duration(FINAL):.1f} s")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="http://46.8.194.107:8090")
    ap.add_argument("--scenes", help="comma-separated scene names to (re-)record; default: all")
    ap.add_argument("--assemble", action="store_true", help="only concat cached segments")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for s in SCENES:
            print(f"{s.name:12s} {s.dur:5.1f}s  {s.route or ('card:' + s.card if s.card else 'clip:' + s.clip['src'])}")
        print(f"total {sum(s.dur for s in SCENES):.1f}s")
        return
    SEG.mkdir(parents=True, exist_ok=True)
    if not a.assemble:
        names = [n.strip() for n in a.scenes.split(",")] if a.scenes else [s.name for s in SCENES]
        unknown = set(names) - {s.name for s in SCENES}
        if unknown:
            sys.exit(f"unknown scenes: {', '.join(sorted(unknown))}")
        base = a.base.rstrip("/")
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            for s in SCENES:
                if s.name in names:
                    print(f"recording {s.name} ({s.dur}s)")
                    if s.clip:
                        render_clip(browser, s)
                    else:
                        webm, ss, marks = record_scene(browser, s, base)
                        encode_segment(webm, ss, s, marks)
            browser.close()
    assemble()
    if MISSED:
        print("\nnot highlighted:\n  " + "\n  ".join(MISSED))


if __name__ == "__main__":
    main()
