"""Requirements analyst agent (mentor feedback, 2026-12-03): checks a lot's announced requirements against VM-653.

  python -m agent.requirements fetch [--n 40] [--include 524346,525366]   # GetTrade JSON + tech spec PDF (strict guard)
  python -m agent.requirements analyse                                     # -> data/agent/agent_requirements.json

What it reads (public lot page data on etender.uzex.uz):
  * GetTrade/{id}: start cost, dates, qualification requirements (names + descriptions), technical evaluation criteria
    (labels + max scores), product descriptions;
  * the technical specification PDF ("texnik topshiriq", via the site's own DownloadFile endpoint), text via pdfplumber.
What it flags (VM-653, annex 2: No.1 a specific manufacturer named, No.2 specs fitted to one supplier, No.3 unjustified,
competition-restricting requirements):
  * charter capital required above the lot's start cost (yuqori) or above 30% of it (o'rta)       -> No.3
  * years of experience required >= 3 (o'rta)                                                     -> No.3
  * equipment units required >= 3, or equipment that must be OWNED (o'rta)                         -> No.3
  * staff/specialists required >= 10 (o'rta)                                                       -> No.3
  * manufacturer / dealer authorisation letter required (o'rta)                                    -> No.1-2
  * brand or model named without "equivalent" (o'rta)                                              -> No.1
  * submission window shorter than 5 days (past)                                                   -> No.3
Rule-based, local, no LLM. Every finding carries the source snippet so the inspector can verify it; findings are
risk signals for review, never conclusions.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
P, RAW, OUT = ROOT / "data" / "processed", ROOT / "data" / "raw" / "etender", ROOT / "data" / "agent"
TRADE_DIR, TZ_DIR = RAW / "trade", RAW / "tech"
API = "https://apietender.uzex.uz"
TZ5 = timezone(timedelta(hours=5))
PRE_CONTRACT = "Баённома шакллантирилган"

NUM = r"(\d[\d\s .,]*\d|\d)"
UNIT = {"млрд": 1e9, "mlrd": 1e9, "млн": 1e6, "mln": 1e6, "минг": 1e3, "ming": 1e3, "тыс": 1e3}
RE_CAPITAL = re.compile(r"(устав|ustav)[^.;\n]{0,90}?" + NUM + r"\s*(млрд|mlrd|млн|mln|минг|ming|тыс)?[^.;\n]{0,12}(сўм|сум|so.?m|руб)?",
                        re.I)
RE_EXP = [re.compile(r"(тажриба|tajriba|опыт|стаж)[^.;\n]{0,60}?(\d{1,2})\s*(йил|yil|лет|года|год)", re.I),
          re.compile(r"(\d{1,2})\s*(йил|yil|лет|года|год)[^.;\n]{0,40}(тажриба|tajriba|опыт|стаж)", re.I)]
EQUIP = r"(бульдозер|buldozer|экскаватор|ekskavator|автокран|кран|kran|самосвал|samosval|каток|katok|грейдер|greyder|погрузчик|yuklagich|техника|texnika|автомобил|avtomobil)"
RE_EQUIP = re.compile(r"(\d{1,3})\s*(та|ta|дона|dona|шт|ед|бирлик)?\.?\s*" + EQUIP, re.I)
RE_OWN = re.compile(r"(ўз мулки|ўз мулкида|o.?z mulki|собственност|на праве собственности)", re.I)
RE_STAFF = re.compile(r"(\d{1,3})\s*(нафар|nafar|человек|киши|kishi)?\s*(мутахассис|mutaxassis|ходим|xodim|сотрудник|специалист|муҳандис|muhandis|инженер)",
                      re.I)
RE_AUTH = re.compile(r"(дилер|diler|авторизац|avtorizats|ишлаб чиқарувчи[^.;\n]{0,40}(хат|рухсат|ваколат)|ishlab chiqaruvchi[^.;\n]{0,40}(xat|ruxsat|vakolat)|"
                     r"письмо производителя|manufacturer.{0,20}letter)", re.I)
RE_BRAND = re.compile(r"(?:марки|марка|модели|модель|бренд|brend|brand|фирмы)\s*[:«\"'(]?\s*[A-Za-z][A-Za-z0-9\-]{1,}", re.I)
RE_MIN_UNITS = re.compile(r"(\d{1,3})\s*(birlikdan|бирликдан|tadan|тадан|единиц)\s*(kam|кам|не менее)[^.;\n]{0,40}?(mexaniz|механиз|texnika|техника|vosita|восита|uskuna|ускуна|transport|транспорт)", re.I)
RE_BALANCE = re.compile(r"(балансида мавжуд|balansida mavjud|на балансе)", re.I)
RE_STAFF_SCORE = re.compile(r"(\d{1,3})\s*-\s*(\d{1,3})\s*(та|ta)\s*(ходим|xodim)\w*\s*(\d{1,3})\s*(балл?|ball?)", re.I)
RE_EQUIV = re.compile(r"эквивал|ekvival|аналог|analog|равноценн|yoki unga teng|ёки унга тенг", re.I)


def _num(s: str) -> float | None:
    s = s.replace(" ", " ").replace(" ", "")
    if s.count(",") and s.count("."):
        s = s.replace(",", "")
    elif s.count(",") == 1 and len(s.split(",")[1]) <= 2:
        s = s.replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def snippet(text: str, m: re.Match, w: int = 110) -> str:
    a, b = max(0, m.start() - w // 2), min(len(text), m.end() + w // 2)
    return re.sub(r"\s+", " ", text[a:b]).strip()


# ---------------------------------------------------------------- fetch
def fetch(n: int, include: list[int]) -> None:
    import httpx

    from scraper.common import USER_AGENT
    deals = pd.read_parquet(P / "etender_deals.parquet").drop_duplicates("trade_id", keep="last")
    pre = deals[deals.deal_status == PRE_CONTRACT].sort_values("protocol_date", ascending=False).trade_id.astype(int).tolist()
    targets = include + [t for t in pre if t not in include][:n]
    TRADE_DIR.mkdir(parents=True, exist_ok=True)
    TZ_DIR.mkdir(parents=True, exist_ok=True)
    cli = httpx.Client(headers={"User-Agent": USER_AGENT, "Origin": "https://etender.uzex.uz",
                                "Referer": "https://etender.uzex.uz/"}, timeout=30)
    ok = 0
    for tid in targets:
        jf = TRADE_DIR / f"{tid}.json"
        if not jf.exists():
            time.sleep(4.5)
            t0 = time.monotonic()
            r = cli.get(f"{API}/api/common/GetTrade/{tid}/0")
            dt = time.monotonic() - t0
            if r.status_code in (403, 429) or dt > 10:
                print(f"STOP: {r.status_code} / {dt:.1f}s on GetTrade {tid} (server guard)")
                break
            if r.status_code != 200:
                print("skip", tid, r.status_code)
                continue
            jf.write_text(r.text, encoding="utf-8")
        d = json.loads(jf.read_text(encoding="utf-8"))
        path = d.get("tech_file_path")
        pf = TZ_DIR / f"{tid}.pdf"
        if path and str(d.get("tech_file_ext", "")).upper() == "PDF" and not pf.exists():
            time.sleep(4.5)
            t0 = time.monotonic()
            r = cli.post(f"{API}/api/common/DownloadFile", params={"path": path})
            dt = time.monotonic() - t0
            if r.status_code in (403, 429) or dt > 15:
                print(f"STOP: {r.status_code} / {dt:.1f}s on tech file {tid} (server guard)")
                break
            if r.status_code == 200 and r.content[:4] == b"%PDF":
                pf.write_bytes(r.content)
        ok += 1
        print(f"[{ok}/{len(targets)}] {tid} ok")
    print("fetched", ok)


# ---------------------------------------------------------------- analyse
def lot_text(d: dict, tid: int) -> tuple[list[tuple[str, str]], str]:
    parts = []
    for q in d.get("js_qualification_fields") or []:
        parts.append(("malaka talabi", f"{q.get('name') or ''} {q.get('description') or ''}"))
    for f in d.get("js_fields") or []:
        parts.append(("baholash mezoni", f"{f.get('label') or ''} (maks. {f.get('max_score')})"))
    try:
        for b in json.loads(d.get("budget_products") or "[]"):
            parts.append(("tovar tavsifi", str(b.get("Description") or "")))
    except ValueError:
        pass
    parts.append(("lot tavsifi", str(d.get("addon_description") or "")))
    tz_status = "yo'q"
    pf = TZ_DIR / f"{tid}.pdf"
    if pf.exists():
        import pdfplumber
        try:
            with pdfplumber.open(pf) as pdf:
                t = "\n".join((pg.extract_text() or "") for pg in pdf.pages[:30])
            tz_status = "o'qildi" if t.strip() else "skaner (OCR kerak)"
            parts.append(("texnik topshiriq", t))
        except Exception:  # noqa: BLE001
            tz_status = "o'qib bo'lmadi"
    return parts, tz_status


def analyse_lot(d: dict, tid: int, lot_id: str) -> tuple[list[dict], dict]:
    start = float(d.get("start_cost") or 0)
    parts, tz_status = lot_text(d, tid)
    out = []

    def add(src, text, m, ind, sev, finding, check):
        out.append({"lot_id": lot_id, "trade_id": tid, "source": src, "requirement_text_uz": snippet(text, m),
                    "indicator_no": ind, "vm653": f"VM-653, 2-ilova, №{ind}", "severity": sev,
                    "finding_uz": finding, "check_uz": check})

    for src, text in parts:
        if not text:
            continue
        for m in RE_CAPITAL.finditer(text):
            v = _num(m.group(2))
            if v is None:
                continue
            mult = UNIT.get((m.group(3) or "").lower(), 1)
            amount = v * mult
            if start and amount > start:
                add(src, text, m, 3, "yuqori", f"Ustav fondi talabi ({amount / 1e6:,.0f} mln so'm) lot boshlang'ich narxidan "
                    f"({start / 1e6:,.0f} mln so'm) yuqori — kichik firmalar ishtirokini cheklashi mumkin.",
                    "Ustav fondi talabining asosini (ish hajmi, xavf) buyurtmachidan so'rang.")
            elif start and amount > 0.3 * start:
                add(src, text, m, 3, "o'rta", f"Ustav fondi talabi lot narxining {amount / start:.0%} iga teng.",
                    "Talab ish hajmiga mutanosibligini tekshiring.")
        for rx in RE_EXP:
            for m in rx.finditer(text):
                yrs = int(next(g for g in m.groups() if g and g.isdigit()))
                if 3 <= yrs <= 30:
                    add(src, text, m, 3, "o'rta", f"Kamida {yrs} yil tajriba talab qilingan — yangi va kichik firmalarni chetlatishi mumkin.",
                        "Tajriba talabi ishning murakkabligiga mutanosibligini tekshiring.")
        for m in RE_EQUIP.finditer(text):
            k = int(m.group(1))
            if 3 <= k <= 200:
                add(src, text, m, 3, "o'rta", f"{k} birlik texnika talab qilingan — ish hajmiga mutanosibligi tekshirilsin.",
                    "Kamroq texnika yoki ijaradagi texnika bilan bajarish mumkinligini tekshiring.")
        for m in RE_MIN_UNITS.finditer(text):
            k = int(m.group(1))
            if k >= 3:
                add(src, text, m, 3, "yuqori" if start and start < 100e6 else "o'rta",
                    f"Kamida {k} birlik texnika/mexanizatsiya vositasi talab qilingan (lot narxi {start / 1e6:,.1f} mln so'm) — "
                    "ish hajmiga nomutanosib bo'lishi mumkin.",
                    "Shu hajmdagi ishni kamroq texnika bilan bajarish mumkinligini va talab asosini buyurtmachidan so'rang.")
        for m in RE_BALANCE.finditer(text):
            add(src, text, m, 3, "o'rta", "Texnika ishtirokchining balansida bo'lishi talab qilingan (ijara qabul qilinmasligi mumkin).",
                "Ijara shartnomasi bilan ham bajarish mumkinligini tekshiring.")
        for m in RE_STAFF_SCORE.finditer(text):  # one finding per scale (first row = top band)
            add(src, text, m, 3, "o'rta", f"Baholashda xodimlar soni ball beradi ({m.group(1)}-{m.group(2)} xodim = {m.group(5)} ball, "
                "kam xodimga kam ball) — yirik firmalarga ustunlik beradi.",
                "Xodimlar soni bo'yicha ball ish sifatiga bog'liqligini tekshiring.")
            break
        for m in RE_OWN.finditer(text):
            add(src, text, m, 3, "o'rta", "Texnika/resurs ishtirokchining o'z mulki bo'lishi talab qilingan (ijara qabul qilinmaydi).",
                "Ijara shartnomasi bilan ham bajarish mumkinligini tekshiring.")
        for m in RE_STAFF.finditer(text):
            k = int(m.group(1))
            if 10 <= k <= 500:
                add(src, text, m, 3, "o'rta", f"Kamida {k} nafar mutaxassis/xodim talab qilingan.",
                    "Xodimlar soni ish hajmiga mutanosibligini tekshiring.")
        for m in RE_AUTH.finditer(text):
            add(src, text, m, 2, "o'rta", "Ishlab chiqaruvchi yoki diler vakolat xati talab qilingan — bitta yetkazib beruvchiga moslashi mumkin.",
                "Bu tovarni bir nechta mustaqil yetkazib beruvchi taklif qila oladimi, tekshiring.")
        if not RE_EQUIV.search(text):
            for m in RE_BRAND.finditer(text):
                if re.search(r"RAL|ГОСТ|GOST|ISO|O.?z\s?DSt|бетон", m.group(0) + text[m.end():m.end() + 8], re.I):
                    continue
                add(src, text, m, 1, "o'rta", "Aniq brend yoki model ko'rsatilgan, \"ekvivalent\" so'zi yo'q.",
                    "Brend talabi qonuniy istisnoga (mavjud uskunaga moslik) kiradimi, tekshiring.")
    try:
        days = (pd.to_datetime(d.get("end_date")) - pd.to_datetime(d.get("start_date"))).days
    except Exception:  # noqa: BLE001
        days = None
    if days is not None and days < 5:
        out.append({"lot_id": lot_id, "trade_id": tid, "source": "e'lon muddati", "requirement_text_uz": f"Takliflar qabul qilish muddati: {days} kun",
                    "indicator_no": 3, "vm653": "VM-653, 2-ilova, №3", "severity": "past",
                    "finding_uz": f"Takliflar uchun atigi {days} kun berilgan — ishtirokchilar soni kamayishi mumkin.",
                    "check_uz": "Muddat qonundagi minimal muddatga mos kelishini tekshiring."})
    # dedupe identical findings
    seen, uniq = set(), []
    for f in out:
        k = (f["finding_uz"], f["requirement_text_uz"][:60])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    sev_rank = {"yuqori": 3, "o'rta": 2, "past": 1}
    summary = {"lot_id": lot_id, "trade_id": tid, "start_cost": start, "n_findings": len(uniq),
               "max_severity": max((f["severity"] for f in uniq), key=lambda s: sev_rank[s], default=None),
               "indicators": sorted({f["indicator_no"] for f in uniq}), "tz_status": tz_status,
               "n_requirements": len(d.get("js_qualification_fields") or []), "n_criteria": len(d.get("js_fields") or [])}
    return uniq, summary


def analyse() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    findings, lots = [], []
    for jf in sorted(TRADE_DIR.glob("*.json")):
        tid = int(jf.stem)
        d = json.loads(jf.read_text(encoding="utf-8"))
        lot_id = str(d.get("display_no") or tid)
        f, s = analyse_lot(d, tid, lot_id)
        findings += f
        lots.append(s)
    meta = {"generated_at": datetime.now(TZ5).isoformat(timespec="seconds"), "n_lots": len(lots),
            "n_lots_with_findings": sum(1 for s in lots if s["n_findings"]), "n_findings": len(findings),
            "method": "rule-based text analysis of announced requirements (qualification, technical criteria, tech spec PDF); "
                      "VM-653 annex 2 No.1-3; local, no LLM",
            "note": "Risk signals for review, not conclusions. Each finding includes the source snippet.",
            "credit": "Risk AI agent (talablar tahlilchisi): NeoTech"}
    (OUT / "agent_requirements.json").write_text(json.dumps({"meta": meta, "lots": lots, "findings": findings},
                                                            ensure_ascii=False, indent=1), encoding="utf-8")
    by = pd.Series([f["severity"] for f in findings]).value_counts().to_dict() if findings else {}
    print(json.dumps(meta, ensure_ascii=False)[:400]); print("by severity", by)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--n", type=int, default=40)
    f.add_argument("--include", default="")
    sub.add_parser("analyse")
    a = ap.parse_args()
    if a.cmd == "fetch":
        fetch(a.n, [int(x) for x in a.include.split(",") if x.strip()])
    else:
        analyse()


if __name__ == "__main__":
    main()
