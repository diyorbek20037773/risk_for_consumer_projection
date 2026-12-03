"""Risk AI agent — automates the journalists' affiliation check for large pre-contract lots.

  python -m agent.run --mode replay [--n 15]      # demo: re-process cached lots "as if now" (zero load on live sites)
  python -m agent.run --mode live [--max 10]      # watch etender for new protocols, fetch PDF + registry, compare
  python -m agent.publish                          # push data/agent/*.json to the public branch `agent-feed`

Per lot (steps written to the activity feed):
  watch   new deal with status "Баённома шакллантирилган" (protocol formed, contract not signed)
  read    protocol PDF -> bidders, prices, submission times, winner + reserve STIR (pdfplumber, no OCR)
  lookup  winner + reserve legal-entity pages on orginfo.uz (robots-allowed, cached; persons stored as salted hashes)
  compare same house address, shared founder/director, cross role, founder chain, phone, email, registration dates
  score   Risk indicators (model v2) + registry link -> 0-100, evidence text (templates, no LLM), VM-653 clause
  queue   recommended for review if >= 2 point-carrying indicators (registry link counts as one)

Local only: no LLM, no external AI API. The kinship heuristic stays internal and is NOT written to the feed
(partner request). Outputs: data/agent/agent_feed.json, data/agent/agent_cases.json (no person data).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
P, RAW, OUT = ROOT / "data" / "processed", ROOT / "data" / "raw", ROOT / "data" / "agent"
PDF_DIR = RAW / "etender" / "protocols"
ORG_DIR = RAW / "registry" / "org"
TZ = timezone(timedelta(hours=5))
MIN_AMOUNT = 0  # no amount threshold (user decision 2026-12-03): every pre-contract lot is checked
PRE_CONTRACT = "Баённома шакллантирилган"

# Registry-link weight from the joint case-control test (journalist lots 24/112 vs matched controls 1/96):
# w = clip(log2(lift), 0, 2.5) * m/(m+30), m = 21 distinct winner-reserve pairs with a link -> ~1.03
REG_LIFT, REG_PAIRS = (24 / 112) / (1 / 96), 21
W_REG = float(np.clip(np.log2(REG_LIFT), 0, 2.5)) * REG_PAIRS / (REG_PAIRS + 30)

FAMILY = {"low_comp_no_drop": "narx", "winner_never_discounts": "narx", "drop_below_expected": "narx",
          "single_bidder": "ishtirok", "cover_pair": "ishtirok", "decorative_bidder": "ishtirok",
          "perennial_runner_up": "ishtirok", "handoff_repeat": "ishtirok", "refusal_ring": "ishtirok",
          "repeat_pair": "ishtirok", "captive_customer": "ishtirok", "fast_submissions": "vaqt",
          "info_leak": "vaqt", "subjective_decides": "narx", "vat_anomaly": "narx", "inn_history": "ishtirok"}
REG_FLAGS = {
    "same_address_house": ("G'olib va zaxira g'olib reyestrda bir uy manzilida ro'yxatdan o'tgan.",
                           "Ikkala firmaning yuridik manzili va ijara/mulk hujjatlarini (bir bino, bir ofis) tekshiring.",
                           "VM-653, 2-ilova, №21"),
    "same_founder": ("Ikkala firmaning ta'sischilari orasida bir xil shaxs bor.",
                     "Ta'sis hujjatlari va ulushlarni Adliya reyestridan tekshiring.", "VM-653, 1-nizom (affillanganlik)"),
    "same_director": ("Ikkala firmaning rahbari bir shaxs.",
                      "Rahbar tayinlanishi va mehnat shartnomalarini tekshiring.", "VM-653, 1-nizom (affillanganlik)"),
    "cross_role": ("Bir firmaning rahbari ikkinchi firmaning ta'sischisi.",
                   "Shaxsning ikkala firmadagi roli va sanalarini tekshiring.", "VM-653, 1-nizom (affillanganlik)"),
    "founder_chain": ("Firmalar uchinchi firma orqali egalik bilan bog'langan.",
                      "Ta'sischi-firmalarning egalik zanjirini tekshiring.", "VM-653, 1-nizom (affillanganlik)"),
    "same_phone": ("Reyestrda ikkala firmaning telefon raqami bir xil.",
                   "Telefon kimga tegishli va takliflarni kim tayyorlaganini tekshiring.", "VM-653, 2-nizom 17-d"),
    "same_email": ("Reyestrda ikkala firmaning email manzili bir xil.",
                   "Email egasi va takliflar yuborilgan hisoblarni (UZEX) tekshiring.", "VM-653, 2-nizom 17-d"),
}
EXTRA_FLAGS = {
    "reg_within_30d": "Ikkala firma bir-biridan 30 kun ichida ro'yxatdan o'tgan.",
    "new_winner": "G'olib tenderdan 180 kundan kam vaqt oldin ro'yxatdan o'tgan.",
}
LINK_FLAGS = list(REG_FLAGS)
# Validated on journalist-exposed lots vs matched controls (joint methods ledger with the partner team, 2026-12-03):
#   new pair (reserve never won before AND winner's first win): 23.8% vs 4.9%  -> strong
#   protocol formed on a weekend:                                 13.8% vs 4.7%  -> medium (shown, not decisive)
# weight = clip(log2(lift), 0, 2.5) * m/(m+30), m = cases with the pattern (174 case lots)
NEWPAIR_W = float(np.clip(np.log2(23.8 / 4.9), 0, 2.5)) * 41 / (41 + 30)
WEEKEND_W = float(np.clip(np.log2(13.8 / 4.7), 0, 2.5)) * 24 / (24 + 30)
LABEL_UZ = {"same_address_house": "bir manzil", "same_founder": "umumiy ta'sischi", "same_director": "bir rahbar",
            "cross_role": "kesishgan rol", "founder_chain": "egalik zanjiri", "same_phone": "bir telefon",
            "same_email": "bir email"}


def now() -> datetime:
    return datetime.now(TZ)


class Feed:
    def __init__(self, mode: str):
        self.mode, self.run_id, self.rows = mode, uuid.uuid4().hex[:8], []

    def log(self, lot: str | None, step: str, status: str, msg: str, **details) -> None:
        row = {"ts": now().isoformat(timespec="seconds"), "run_id": self.run_id, "lot": lot, "step": step,
               "status": status, "message_uz": msg, "details": details, "mode": self.mode}
        self.rows.append(row)
        print(f"{row['ts'][11:19]} {step:<7} {status:<7} {lot or '':<15} {msg}")


def _mask_stir(stir) -> str | None:
    if stir is None or (isinstance(stir, float) and math.isnan(stir)):
        return None
    s = str(stir)
    if s[:1] in "23" and len(s) == 9:
        return s
    from api.masking import alias_for
    return alias_for(s)


def model_weights() -> dict[str, float]:
    w = {}
    for line in (ROOT / "docs" / "model_v2.md").read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 8 and c[0] != "Signal" and not c[0].startswith("---"):
            try:
                w[c[0]] = float(c[6])
            except ValueError:
                pass
    return w


def load_context() -> dict:
    deals = pd.read_parquet(P / "etender_deals.parquet").drop_duplicates("trade_id", keep="last").set_index("trade_id")
    scores = pd.read_parquet(P / "lot_scores.parquet").drop_duplicates("trade_id", keep="last").set_index("trade_id")
    org = pd.read_parquet(P / "registry_org.parquet") if (P / "registry_org.parquet").exists() else pd.DataFrame()
    org = org.drop_duplicates("stir", keep="last").set_index("stir") if len(org) else org
    # first win date per firm (prior-only checks for the validated "new pair" signal)
    first_win = (deals.dropna(subset=["winner_stir"]).assign(w=lambda x: x.winner_stir.astype(str))
                 .groupby("w").protocol_date.min())
    return {"deals": deals, "scores": scores, "org": org, "w": model_weights(), "first_win": first_win}


def read_protocol(trade_id: int) -> dict | None:
    from pipeline.protocols import parse_pdf
    f = PDF_DIR / f"{trade_id}.pdf"
    if not f.exists():
        return None
    r = parse_pdf(f)
    lot, bids = r["lot"], r["bids"]
    return {"winner_stir": lot.get("winner_stir"), "reserve_stir": lot.get("reserve_stir"),
            "n_bids": len(bids), "eval_method": lot.get("eval_method"),
            "prices": sorted([b.get("price_total") for b in bids if b.get("price_total")]),
            "times": sorted([str(b.get("submitted_at")) for b in bids if b.get("submitted_at") is not None])}


def process_lot(trade_id: int, ctx: dict, feed: Feed) -> dict | None:
    from ml.registry_links import _pair
    d = ctx["deals"].loc[trade_id] if trade_id in ctx["deals"].index else None
    lot_id = str(d.lot_number) if d is not None else str(trade_id)
    if d is None:
        feed.log(lot_id, "watch", "skipped", "Bitim ro'yxatda topilmadi.")
        return None
    amt = float(d.start_amount or 0)
    feed.log(lot_id, "watch", "ok", f"Yangi bayonnoma: {amt / 1e6:,.0f} mln so'm, {int(d.n_participants)} ishtirokchi.",
             status_etender=d.deal_status, customer=d.customer_name)
    p = read_protocol(trade_id)
    if p is None:
        feed.log(lot_id, "read", "skipped", "Bayonnoma PDF hali yuklanmagan.")
        return None
    feed.log(lot_id, "read", "ok", f"Bayonnoma o'qildi: {p['n_bids']} ta taklif, g'olib va zaxira g'olib aniqlandi.",
             n_bids=p["n_bids"], eval_method=p["eval_method"])
    ws, rs = (str(p["winner_stir"]) if p["winner_stir"] else None), (str(p["reserve_stir"]) if p["reserve_stir"] else None)
    org = ctx["org"]
    links, reg_status = {}, "no_reserve"
    if ws and rs and ws[:1] in "23" and rs[:1] in "23" and ws != rs:
        if len(org) and ws in org.index and rs in org.index and org.loc[ws].get("found", True) and org.loc[rs].get("found", True):
            feed.log(lot_id, "lookup", "ok", "Reyestr (orginfo.uz): g'olib va zaxira g'olib sahifalari o'qildi.",
                     sources=["orginfo.uz"])
            A, B = org.loc[ws].to_dict(), org.loc[rs].to_dict()
            A["stir"], B["stir"] = ws, rs
            for X in (A, B):
                for k, v in list(X.items()):
                    if isinstance(v, np.ndarray):
                        X[k] = v.tolist()
                X["reg_date"] = pd.to_datetime(X.get("reg_date"), errors="coerce")
            r = _pair(A, B, pd.to_datetime(d.protocol_date).tz_localize(None) if pd.notna(d.protocol_date) else pd.NaT)
            links = {k: bool(r[k]) for k in LINK_FLAGS + list(EXTRA_FLAGS)}   # kinship intentionally excluded
            links["any_link"] = any(links[k] for k in LINK_FLAGS)
            reg_status = "evaluated"
            found = [k for k in LINK_FLAGS if links[k]]
            feed.log(lot_id, "compare", "ok",
                     ("Bog'lanish topildi: " + ", ".join(LABEL_UZ[k] for k in found)) if found else "Reyestrda bog'lanish topilmadi.",
                     **{k: v for k, v in links.items()})
        else:
            reg_status = "registry_not_fetched"
            feed.log(lot_id, "lookup", "skipped", "Firmalardan biri reyestrdan hali yuklanmagan.")
    else:
        reg_status = "reserve_or_winner_not_legal_entity" if ws and rs else "no_reserve"
        feed.log(lot_id, "lookup", "skipped", "Zaxira g'olib yo'q yoki yakka tadbirkor — reyestr solishtirilmaydi.")

    # behaviour signals from model v2 + registry link
    sc = ctx["scores"].loc[trade_id] if trade_id in ctx["scores"].index else None
    W = ctx["w"]
    sigs = json.loads(sc.signals_json) if sc is not None and isinstance(sc.signals_json, str) else []
    total_w = sum(W.values()) + W_REG
    signals, evidence, checks, vm = [], [], [], []
    S = 0.0
    for s in sigs:
        if s.get("points", 0) <= 0:
            continue
        w = float(W.get(s["key"], s.get("weight", 0)))
        S += w
        signals.append({"code": s["key"], "family": FAMILY.get(s["key"], "boglanish"), "weight": round(w, 3),
                        "text_uz": s["text"], "check_uz": s.get("check"), "vm653": s.get("vm653")})
        evidence.append(s["text"]); checks.append(s.get("check")); vm.append(s.get("vm653"))
    if links.get("any_link"):
        S += W_REG
        for k in LINK_FLAGS:
            if links[k]:
                t, c, v = REG_FLAGS[k]
                signals.append({"code": f"registry_{k}", "family": "boglanish", "weight": round(W_REG, 3),
                                "text_uz": t, "check_uz": c, "vm653": v})
                evidence.append(t); checks.append(c); vm.append(v)
    # validated behaviour signals (prior-only)
    day = pd.to_datetime(d.protocol_date).normalize() if pd.notna(d.protocol_date) else None
    fw = ctx["first_win"]
    def no_prior_win(stir):
        if not stir or day is None:
            return False
        f = fw.get(str(stir))
        return f is None or pd.isna(f) or pd.to_datetime(f).normalize() >= day
    new_pair = bool(ws and rs and ws != rs and no_prior_win(rs) and no_prior_win(ws))
    weekend = bool(day is not None and day.dayofweek >= 5)
    if new_pair:
        S += NEWPAIR_W
        t = "Yangi juftlik: zaxira g'olib bundan oldin hech qachon yutmagan, g'olib esa birinchi marta yutyapti."
        c = "Ikki firmaning tashkil etilgan sanasi, ta'sischilari va bir-biri bilan bog'liqligini tekshiring."
        signals.append({"code": "new_pair", "family": "ishtirok", "weight": round(NEWPAIR_W, 3), "text_uz": t,
                        "check_uz": c, "vm653": "VM-653, 2-ilova, №9", "validated": "kuchli"})
        evidence.append(t); checks.append(c); vm.append("VM-653, 2-ilova, №9")
    if weekend:
        S += WEEKEND_W
        t = "Bayonnoma dam olish kunida shakllantirilgan."
        signals.append({"code": "weekend_protocol", "family": "vaqt", "weight": round(WEEKEND_W, 3), "text_uz": t,
                        "check_uz": "Bayonnoma va takliflar vaqtini (komissiya yig'ilishi) tekshiring.", "vm653": None,
                        "validated": "o'rtacha"})
        evidence.append(t)
    links["new_pair"], links["weekend_protocol"] = new_pair, weekend
    for k, t in EXTRA_FLAGS.items():
        if links.get(k):
            evidence.append(t)
    n_ind = len({s["family"] + s["code"] for s in signals if not s["code"].startswith("registry_")}) + int(bool(links.get("any_link")))
    agent_score = int(min(100, round(100 * S / total_w)))
    # recommend only on VALIDATED strong evidence: registry link or new pair (each ~5-20x more common in exposed lots)
    strong = [n for n, v in (("reyestr bog'lanishi", links.get("any_link")), ("yangi juftlik", new_pair)) if v]
    recommend = bool(strong)
    feed.log(lot_id, "score", "ok", f"Ball {agent_score}/100: {n_ind} ta indikator"
             + (" (reyestr bog'lanishi bilan)." if links.get("any_link") else "."), agent_score=agent_score, n_indicators=n_ind)
    feed.log(lot_id, "queue", "ok" if recommend else "skipped",
             ("Tekshiruvga tavsiya etiladi (" + ", ".join(strong) + ") → qo'mita navbatiga qo'yildi.") if recommend
             else "Kuzatuvda qoldi (tasdiqlangan kuchli signal yo'q).", strong_signals=strong)
    return {
        "lot_id": lot_id, "trade_id": int(trade_id), "title": d.title, "customer": d.customer_name,
        "region": None, "region_name": None, "sector": None, "amount_som": amt,
        "score": agent_score, "agent_score": agent_score, "score_raw": round(S, 3), "signals": signals,
        "has_protocol": True, "n_participants": int(d.n_participants), "protocol_date": str(d.protocol_date),
        "batch_size": 1, "batch_lot_ids": [lot_id], "hours_to_contract": None, "from_commission": False,
        "status": "agent_recommended" if recommend else "agent_watch",
        "winner_stir": _mask_stir(ws), "reserve_stir": _mask_stir(rs), "registry_status": reg_status,
        "links": links, "evidence_uz": evidence, "checks_uz": [c for c in checks if c], "vm653": [v for v in vm if v],
        "source_urls": [f"https://etender.uzex.uz/lot/{trade_id}"]
                       + ([f"https://orginfo.uz/uz/search/all/?q={ws}", f"https://orginfo.uz/uz/search/all/?q={rs}"]
                          if reg_status == "evaluated" else []),
        "processed_at": now().isoformat(timespec="seconds"), "mode": feed.mode,
    }


def replay_targets(ctx: dict, n: int) -> list[int]:
    rl = pd.read_parquet(P / "registry_links.parquet")
    ev = rl[rl.status == "evaluated"].copy()
    ev = ev[ev.trade_id.map(lambda t: (PDF_DIR / f"{t}.pdf").exists())]
    ev = ev.sort_values("protocol_date", ascending=False)
    hits = ev[ev.any_link == 1].trade_id.tolist()
    rest = [t for t in ev.trade_id.tolist() if t not in hits]
    pick = rest[: max(0, n - len(hits))] + hits
    pre = ctx["deals"].index[ctx["deals"].deal_status == PRE_CONTRACT]
    pick += [t for t in pre if (PDF_DIR / f"{t}.pdf").exists() and t not in pick][:3]
    return pick[: n + 3]


def live_targets(ctx: dict, max_lots: int, feed: Feed) -> list[int]:
    """New pre-contract large deals from the newest DealsList page; download their PDFs and registry pages (strict)."""
    import httpx
    from scraper.common import PoliteClient, get_logger
    from scraper import etender_protocols as ep
    from scraper import registry as reg
    log = get_logger("agent")
    cli = PoliteClient("https://etender.uzex.uz", delay=(4.0, 5.0), log=log)
    cli.client.timeout = httpx.Timeout(30.0)
    t0 = time.monotonic()
    rows = cli.request("POST", "https://apietender.uzex.uz/api/common/DealsList", json={"From": 1, "To": 101, "System_Id": 0}).json()
    if time.monotonic() - t0 > 10:
        feed.log(None, "watch", "error", "etender sekin javob berdi — agent to'xtadi (server himoyasi).")
        return []
    cand = []
    for r in rows:
        tid = int(r.get("trade_id") or r.get("TradeId") or 0)
        status = str(r.get("deal_status") or r.get("status_name") or "")
        amt = float(r.get("start_amount") or r.get("StartAmount") or 0)
        if tid and PRE_CONTRACT in status:
            cand.append(tid)
    feed.log(None, "watch", "ok", f"etender: {len(rows)} ta yangi bitim ko'rildi, {len(cand)} tasi shartnomagacha.")
    cand = cand[:max_lots]
    for tid in cand:
        if (PDF_DIR / f"{tid}.pdf").exists():
            continue
        cli._wait(); t1 = time.monotonic()
        r = cli.client.post(ep.URL, json={"keyword": ep.keyword(tid), "lang": 2})
        cli._last = time.monotonic()
        if r.status_code != 200 or not r.content.startswith(b"%PDF") or time.monotonic() - t1 > 10:
            feed.log(str(tid), "read", "error", "Bayonnomani yuklab bo'lmadi yoki server sekin — to'xtatildi.")
            break
        (PDF_DIR / f"{tid}.pdf").write_bytes(r.content)
    # registry pages for winner + reserve of these lots
    stirs = set()
    for tid in cand:
        p = read_protocol(tid)
        if p:
            stirs |= {str(s) for s in (p["winner_stir"], p["reserve_stir"]) if s and str(s)[:1] in "23"}
    todo = [s for s in stirs if not (ORG_DIR / f"{s}.html").exists()]
    if todo:
        tmp = RAW / "registry" / "_agent_targets.csv"
        pd.DataFrame({"stir": todo}).to_csv(tmp, index=False)
        reg.ORG_TARGETS = tmp
        try:
            reg.orgfetch(None)
        except Exception as e:  # noqa: BLE001
            feed.log(None, "lookup", "error", f"Reyestr yuklash to'xtadi: {e}")
        reg.orgparse()
        ctx["org"] = pd.read_parquet(P / "registry_org.parquet").drop_duplicates("stir", keep="last").set_index("stir")
    return cand


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["replay", "live"], default="replay")
    ap.add_argument("--n", type=int, default=15, help="replay: number of lots")
    ap.add_argument("--max", type=int, default=10, help="live: max new lots per run")
    ap.add_argument("--delay", type=float, default=1.5, help="replay: seconds between lots (demo pacing)")
    ap.add_argument("--include", default="", help="replay: comma-separated trade_ids to add (e.g. lots the partner app already has)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    feed = Feed(a.mode)
    ctx = load_context()
    feed.log(None, "watch", "ok", "Agent ishga tushdi" + (" (qayta o'ynatish: keshdagi lotlar, saytlarga yuklama yo'q)."
                                                        if a.mode == "replay" else " (jonli rejim)."))
    targets = replay_targets(ctx, a.n) if a.mode == "replay" else live_targets(ctx, a.max, feed)
    if a.mode == "replay" and a.include:
        targets = [int(t) for t in a.include.split(",") if t.strip()] + [t for t in targets if str(t) not in a.include.split(",")]
    cases = []
    for tid in targets:
        c = process_lot(int(tid), ctx, feed)
        if c:
            cases.append(c)
        if a.mode == "replay":
            time.sleep(a.delay)
    rec = sum(c["status"] == "agent_recommended" for c in cases)
    links = sum(bool(c["links"].get("any_link")) for c in cases)
    feed.log(None, "queue", "ok", f"Tugadi: {len(cases)} ta lot tekshirildi, {links} tasida reyestr bog'lanishi, "
                                  f"{rec} tasi tekshiruvga tavsiya etildi.", n_lots=len(cases), n_links=links, n_recommended=rec)
    meta = {"generated_at": now().isoformat(timespec="seconds"), "mode": a.mode, "run_id": feed.run_id,
            "registry_weight": round(W_REG, 3), "min_amount": MIN_AMOUNT,
            "note": "Risk signals for review, not accusations. No person data; kinship heuristic not published.",
            "credit": "Risk AI agent: NeoTech"}
    (OUT / "agent_feed.json").write_text(json.dumps({"meta": meta, "events": feed.rows}, ensure_ascii=False, indent=1, default=str),
                                         encoding="utf-8")
    (OUT / "agent_cases.json").write_text(json.dumps({"meta": meta, "cases": cases}, ensure_ascii=False, indent=1, default=str),
                                          encoding="utf-8")
    print(f"written {OUT / 'agent_feed.json'} ({len(feed.rows)} events), agent_cases.json ({len(cases)} cases)")


if __name__ == "__main__":
    main()
