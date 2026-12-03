"""Company registry lookup (legal address + registration date) via the public orginfo.uz search page.

  python -m scraper.registry targets      # build data/raw/registry/_targets.csv (legal-entity STIRs from protocols)
  python -m scraper.registry fetch        # 1 request per STIR, 2.5-3.5 s apart, cached, resumable
  python -m scraper.registry parse        # -> data/processed/registry.parquet
  python -m scraper.registry orgtargets   # winner+reserve legal-entity STIRs of protocol lots >= 500 mln UZS, not cached
  python -m scraper.registry orgfetch     # search page (if not cached) + organization page, cached in data/raw/registry/org/
  python -m scraper.registry orgparse     # -> data/processed/registry_org.parquet (persons/phones/emails hashed only)

Rules: public search page only (allowed by robots.txt; /api/ and PDFs are disallowed and not used),
identified User-Agent, one request at a time, every response cached. Only legal entities (STIR starting
with 2 or 3) are looked up — individual entrepreneurs (personal data) are skipped on purpose.
"""
from __future__ import annotations

import argparse
import html
import re
import sys

import pandas as pd

from scraper.common import RAW, PoliteClient, get_logger

ROOT = RAW.parent.parent
OUT = RAW / "registry"
CACHE = OUT / "search"
TARGETS = OUT / "_targets.csv"
CARD = re.compile(r'<a href="(/\w+/organization/[^"]+)"[^>]*og-card.*?</a>', re.S)


def targets() -> None:
    sys.path.insert(0, str(ROOT))
    from ml.inn_profile import norm
    P = ROOT / "data" / "processed"
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    deals = pd.read_parquet(P / "etender_deals.parquet", columns=["winner_name", "winner_stir"])
    deals["firm"] = norm(deals.winner_name).to_numpy()
    stir = deals.dropna(subset=["winner_stir"]).drop_duplicates("firm").set_index("firm").winner_stir
    lots = pd.read_parquet(P / "protocol_lots.parquet")
    st = {stir.get(f) for f in set(norm(bids.bidder_name))} | set(lots.winner_stir.dropna()) | set(lots.reserve_stir.dropna())
    # customers of protocol lots too (VM-653 indicator 23: customer and bidder share an address)
    cust = pd.read_parquet(P / "etender_deals.parquet", columns=["trade_id", "customer_stir"])
    st |= set(cust[cust.trade_id.isin(lots.trade_id)].customer_stir.dropna().astype(str))
    st = sorted(s for s in st if isinstance(s, str) and s.isdigit() and len(s) == 9 and s[0] in "23")
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"stir": st}).to_csv(TARGETS, index=False)
    print("targets:", len(st))


def fetch(limit: int | None) -> None:
    log = get_logger("registry")
    cli = PoliteClient("https://orginfo.uz", delay=(2.5, 3.5), log=log)
    CACHE.mkdir(parents=True, exist_ok=True)
    todo = [s for s in pd.read_csv(TARGETS, dtype=str).stir if not (CACHE / f"{s}.html").exists()]
    if limit:
        todo = todo[:limit]
    log.info("registry fetch: %d to go", len(todo))
    for i, s in enumerate(todo, 1):
        r = cli.request("GET", "https://orginfo.uz/uz/search/all/", params={"q": s})
        (CACHE / f"{s}.html").write_text(r.text, encoding="utf-8")
        if i % 50 == 0:
            log.info("registry %d/%d", i, len(todo))
    log.info("registry fetch done")


def _clean(x: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def parse() -> None:
    rows = []
    for f in sorted(CACHE.glob("*.html")):
        s = f.stem
        t = f.read_text(encoding="utf-8", errors="ignore")
        for m in CARD.finditer(t):
            card = m.group(0)
            sp = re.search(r'rounded-5">\s*(\d{9})\s*<', card)
            if not sp or sp.group(1) != s:
                continue
            date = re.search(r'calendar\.svg[^>]*>\s*([0-9]{2}\.[0-9]{2}\.[0-9]{4})', card)
            name = re.search(r'<h6 class="card-title">(.*?)</h6>', card, re.S)
            addr = re.search(r'location\.svg[^>]*>(.*?)</p>', card, re.S)
            rows.append({"stir": s, "reg_date": pd.to_datetime(date.group(1), dayfirst=True) if date else pd.NaT,
                         "reg_name": _clean(name.group(1)) if name else None,
                         "address": _clean(addr.group(1)) if addr else None,
                         "org_path": m.group(1)})
            break
    d = pd.DataFrame(rows)
    if len(d):
        d["region"] = d.address.str.split(",").str[0].str.strip()
        d["address_key"] = (d.address.fillna("").str.lower().str.replace(r"[ʻʼ'‘’`\".,]", "", regex=True)
                            .str.replace(r"\s+", " ", regex=True).str.strip())
    d.to_parquet(ROOT / "data" / "processed" / "registry.parquet", index=False)
    n = len(list(CACHE.glob("*.html")))
    print(f"parsed {len(d)} / {n} cached; with address: {d.address.notna().sum() if len(d) else 0}; with date: {d.reg_date.notna().sum() if len(d) else 0}")


# ------------------------------------------------------------------ organization pages
ORG = OUT / "org"
ORG_BAD = ORG / "_bad"
ORG_TARGETS = OUT / "_org_targets.csv"
ORG_NOTFOUND = OUT / "_org_notfound.csv"
ORG_STATE = OUT / "_org_state.json"
BIG = 500_000_000
LEGAL = re.compile(r"^[23]\d{8}$")
CAPTCHA = re.compile(r"captcha|just a moment|cf-chl|attention required", re.I)


def _org_path(stir: str, text: str) -> str | None:
    for m in CARD.finditer(text):
        sp = re.search(r'rounded-5">\s*(\d{9})\s*<', m.group(0))
        if sp and sp.group(1) == stir:
            return m.group(1)
    return None


def _notfound() -> set[str]:
    if not ORG_NOTFOUND.exists():
        return set()
    return set(pd.read_csv(ORG_NOTFOUND, dtype=str).stir)


def orgtargets() -> None:
    P = ROOT / "data" / "processed"
    lots = pd.read_parquet(P / "protocol_lots.parquet")
    big = lots[(lots.currency == "UZS") & (lots.start_amount >= BIG)]
    rows = []
    for role in ("winner", "reserve"):
        v = big[f"{role}_stir"].dropna().astype(str)
        rows += [(x, role) for x in v if LEGAL.match(x)]
    t = pd.DataFrame(rows, columns=["stir", "role"]).groupby("stir").agg(
        role=("role", lambda r: "+".join(sorted(set(r)))), n_lots=("role", "size")).reset_index()
    done = {f.stem for f in ORG.glob("*.html")} | _notfound()
    todo = t[~t.stir.isin(done)].sort_values("n_lots", ascending=False)
    OUT.mkdir(parents=True, exist_ok=True)
    todo.to_csv(ORG_TARGETS, index=False)
    print(f"big protocol lots: {len(big)}; legal-entity winner/reserve STIRs: {len(t)}; "
          f"already cached/not-found: {len(t) - len(todo)}; to fetch: {len(todo)}; "
          f"search page already cached: {sum((CACHE / f'{s}.html').exists() for s in todo.stir)} -> {ORG_TARGETS}")


class _Stop(Exception):
    pass


def orgfetch(limit: int | None) -> None:
    """One request at a time, 2.5-3.5 s apart. Stops (no retry loop) on 403/429/CAPTCHA,
    3 consecutive timeouts/5xx, median latency of the last 10 > 15 s, or 2 consecutive pages
    that do not carry the requested STIR."""
    import json
    import statistics
    import time
    from collections import deque
    from datetime import datetime

    import httpx

    log = get_logger("registry_org")
    cli = PoliteClient("https://orginfo.uz", delay=(2.5, 3.5), log=log)
    cli.client.timeout = httpx.Timeout(30.0)
    ORG.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    nf = _notfound()
    todo = [s for s in pd.read_csv(ORG_TARGETS, dtype=str).stir
            if not (ORG / f"{s}.html").exists() and s not in nf]
    if limit:
        todo = todo[:limit]
    log.info("org fetch start: %d firms", len(todo))
    times: deque[float] = deque(maxlen=10)
    st = {"ok": 0, "not_found": 0, "requests": 0, "bad": 0}
    consec = {"bad": 0, "mismatch": 0}
    t_run = time.monotonic()

    def get(url: str, **kw):
        cli._wait()
        t0 = time.monotonic()
        r, err = None, None
        try:
            r = cli.client.get(url, **kw)
        except httpx.HTTPError as e:
            err = f"{type(e).__name__}: {e}"
        cli._last = time.monotonic()
        dt = time.monotonic() - t0
        st["requests"] += 1
        if r is not None and r.status_code in (403, 429):
            raise _Stop(f"HTTP {r.status_code} on {url} (not bypassing)")
        if r is not None and CAPTCHA.search(r.text[:20000]):
            ORG_BAD.mkdir(parents=True, exist_ok=True)
            (ORG_BAD / f"captcha_{int(time.time())}.html").write_text(r.text, encoding="utf-8")
            raise _Stop(f"CAPTCHA/challenge page on {url}")
        if r is None or r.status_code >= 500:
            consec["bad"] += 1
            st["bad"] += 1
            log.warning("%s -> %s (%.1fs) consecutive_bad=%d", url, err or r.status_code, dt, consec["bad"])
            if consec["bad"] >= 3:
                raise _Stop("3 consecutive timeouts/5xx")
            return None
        consec["bad"] = 0
        times.append(dt)
        if len(times) >= 10 and statistics.median(times) > 15:
            raise _Stop(f"median latency {statistics.median(times):.1f}s over last 10")
        return r

    def mark_nf(stir: str, why: str) -> None:
        new = not ORG_NOTFOUND.exists()
        with ORG_NOTFOUND.open("a", encoding="utf-8", newline="") as f:
            if new:
                f.write("stir,reason,at\n")
            f.write(f"{stir},{why},{datetime.now().isoformat(timespec='seconds')}\n")
        st["not_found"] += 1

    i = 0
    try:
        while i < len(todo):
            s = todo[i]
            sc = CACHE / f"{s}.html"
            if not sc.exists():
                r = get("https://orginfo.uz/uz/search/all/", params={"q": s})
                if r is None:
                    continue  # retry the same STIR after the normal pause
                sc.write_text(r.text, encoding="utf-8")
            path = _org_path(s, sc.read_text(encoding="utf-8", errors="ignore"))
            if not path:
                mark_nf(s, "no_search_card")
                i += 1
                continue
            r = get("https://orginfo.uz" + path)
            if r is None:
                continue
            if r.status_code == 404:
                mark_nf(s, "org_404")
                i += 1
                continue
            if f'"taxID": "{s}"' not in r.text and f"STIR {s}" not in r.text:
                consec["mismatch"] += 1
                ORG_BAD.mkdir(parents=True, exist_ok=True)
                (ORG_BAD / f"{s}.html").write_text(r.text, encoding="utf-8")
                log.warning("stir=%s page does not carry the STIR (HTTP %s)", s, r.status_code)
                if consec["mismatch"] >= 2:
                    raise _Stop("2 consecutive pages without the requested STIR")
                mark_nf(s, "stir_mismatch")
                i += 1
                continue
            consec["mismatch"] = 0
            tmp = ORG / f"{s}.tmp"
            tmp.write_text(r.text, encoding="utf-8")
            tmp.replace(ORG / f"{s}.html")
            st["ok"] += 1
            i += 1
            if i % 25 == 0:
                el = time.monotonic() - t_run
                log.info("org %d/%d ok=%d nf=%d req=%d median=%.2fs eta=%.0f min", i, len(todo), st["ok"],
                         st["not_found"], st["requests"], statistics.median(times) if times else 0,
                         (len(todo) - i) * el / i / 60)
    except _Stop as e:
        log.error("STOPPING org fetch: %s", e)
        st["stopped"] = str(e)
    except KeyboardInterrupt:
        log.warning("interrupted")
    finally:
        el = time.monotonic() - t_run
        state = {"finished_at": datetime.now().isoformat(timespec="seconds"), "processed": i,
                 "planned": len(todo), **st, "elapsed_s": round(el, 1),
                 "median_response_s": round(statistics.median(times), 3) if times else None,
                 "cached_org_pages": len(list(ORG.glob("*.html")))}
        ORG_STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")
        log.info("org fetch end: %s", state)


_CAD_NUM = re.compile(r"\b\d{1,2}:\d{2}:\d{2}:\d{2}:\d{2}:\d{1,5}(?::\d{1,5})?\b")


def _section(t: str, label: str) -> str:
    m = re.search(r'<section[^>]*aria-label="' + label + r'"(.*?)</section>', t, re.S)
    return m.group(1) if m else ""


def _parse_org(stir: str, t: str) -> dict:
    import json
    from datetime import datetime

    from pipeline import registry_norm as rn

    ent: dict = {}
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            j = json.loads(m.group(1))
        except ValueError:
            continue
        for e in (j if isinstance(j, list) else [j]):
            me = e.get("mainEntity") if isinstance(e, dict) else None
            if isinstance(me, dict) and str(me.get("taxID")) == stir:
                ent = me
    name = ent.get("name")
    reg = ent.get("foundingDate")
    if not reg:
        m = re.search(r"Ro'yxatdan o'tgan sana</span>.*?<time datetime=\"([0-9-]{10})\"", t, re.S)
        reg = m.group(1) if m else None
    a = ent.get("address") or {}
    addr = " ".join(x for x in [a.get("addressLocality"), a.get("streetAddress")] if x) if isinstance(a, dict) else ""
    if not addr:
        m = re.search(r"Manzili\s*</span>\s*</div>\s*<div class=\"col-6\">(.*?)</div>", t, re.S)
        addr = _clean(m.group(1)) if m else ""
    addr = re.sub(r"\s+", " ", addr).strip() or None
    emp = ent.get("employee")
    director = emp.get("name") if isinstance(emp, dict) else None
    if not director:
        m = re.search(r"<span>Rahbar</span>.*?<span>(.*?)</span>", _section(t, "Boshqaruv ma'lumotlari"), re.S)
        director = _clean(m.group(1)) if m else None
    # founders: HTML section (names); JSON-LD as fallback. Names only, no STIR on the page.
    sec = _section(t, "Ta'sischilar")
    founders = [_clean(x) for x in re.findall(r'href="/\w+/search/founders/\?q=[^"]*"[^>]*>\s*<span>(.*?)</span>', sec, re.S)]
    if not founders:
        fl = ent.get("founder") or []
        founders = [f.get("name") for f in (fl if isinstance(fl, list) else [fl]) if isinstance(f, dict) and f.get("name")]
    n_placeholder = sum(rn.is_placeholder_founder(f) for f in founders)
    founders = [f for f in founders if not rn.is_placeholder_founder(f)]
    pf = [f for f in founders if not rn.is_firm_name(f)]
    ff = [f for f in founders if rn.is_firm_name(f)]
    contact = _section(t, "Kontakt ma'lumotlar")
    phone = ent.get("telephone")
    if not phone:
        m = re.search(r'href="tel:([^"]+)"', contact)
        phone = m.group(1) if m else None
    email = ent.get("email")
    if not email:
        m = re.search(r'href="mailto:([^"]+)"', contact)
        email = m.group(1) if m else None
    cad = None
    plain = _clean(t)
    for m in re.finditer(r"kadastr|кадастр", plain, re.I):
        c = _CAD_NUM.search(plain[m.start():m.start() + 300])
        if c:
            cad = c.group(0)
            break
    n = rn.addr_norm(addr) if addr else ""
    parts = rn.addr_parts(n) if n else {"house": None, "street": [], "core": "", "district": None}
    hk = f"{' '.join(parts['street'])}|{parts['house']}" if parts["street"] and parts["house"] else None
    persons = ([director] if director else []) + pf
    return {
        "stir": stir, "found": bool(ent) or bool(director or founders or addr),
        "firm_key_hash": rn.h(rn.firm_key(name)) if name else None,
        "reg_date": pd.to_datetime(reg, errors="coerce") if reg else pd.NaT,
        "address_raw": addr, "addr_norm": n or None, "address_house_key": hk,
        "addr_core": parts["core"] or None, "addr_house": parts["house"],
        "addr_house_alt": rn.house_alt(n) if n else None,
        "addr_street": list(parts["street"]), "addr_district": parts["district"],
        "director_hash": rn.h(rn.person_key(director)) if director else None,
        "founder_hashes": sorted({rn.h(rn.person_key(f)) for f in pf if rn.person_key(f)}),
        "founder_firm_hashes": sorted({rn.h(rn.firm_key(f)) for f in ff if rn.firm_key(f)}),
        "founder_firm_keys": sorted({rn.firm_key(f) for f in ff if rn.firm_key(f)}),  # firms only, not persons
        "kin_triples": [rn.kin_triple(p) for p in persons],
        "n_founders": len(founders), "n_placeholder_founders": n_placeholder, "n_person_founders": len(pf), "n_firm_founders": len(ff),
        "phone_hash": rn.h(rn.phone_key(phone)), "email_hash": rn.h(rn.email_key(email)),
        "cadastre_hash": rn.h(cad) if cad else None,
        "fetched_at": (pd.Timestamp(datetime.fromtimestamp((ORG / f"{stir}.html").stat().st_mtime))
                       if (ORG / f"{stir}.html").exists() else pd.NaT),
    }


def orgparse() -> None:
    from pipeline import registry_norm as rn

    rows = []
    for f in sorted(ORG.glob("*.html")):
        try:
            rows.append(_parse_org(f.stem, f.read_text(encoding="utf-8", errors="ignore")))
        except Exception as e:  # noqa: BLE001 - one bad page must not kill the run
            rows.append({"stir": f.stem, "found": False, "parse_error": f"{type(e).__name__}: {e}"})
    d = pd.DataFrame(rows)
    # legal-entity founders -> STIR, best effort: unique exact firm-key match against firm names we already know
    P = ROOT / "data" / "processed"
    names = []
    if (P / "registry.parquet").exists():
        r = pd.read_parquet(P / "registry.parquet", columns=["stir", "reg_name"])
        names += list(zip(r.reg_name, r.stir))
    deals = pd.read_parquet(P / "etender_deals.parquet",
                            columns=["winner_name", "winner_stir", "customer_name", "customer_stir"])
    names += list(zip(deals.winner_name, deals.winner_stir)) + list(zip(deals.customer_name, deals.customer_stir))
    k2s: dict[str, set] = {}
    for nm, s in names:
        if isinstance(s, str) and LEGAL.match(s) and isinstance(nm, str):
            k2s.setdefault(rn.firm_key(nm), set()).add(s)
    d["founder_stirs"] = [sorted({next(iter(k2s[k])) for k in (ks if isinstance(ks, list) else [])
                                  if k in k2s and len(k2s[k]) == 1}) for ks in d.get("founder_firm_keys", [])]
    # founder_firm_keys are only needed for the STIR lookup; dropped so that a person misclassified as a
    # firm can never reach data/processed in clear text
    d = d.drop(columns=["founder_firm_keys"], errors="ignore")
    out = P / "registry_org.parquet"
    d.to_parquet(out, index=False)
    n = len(d)
    if not n:
        print("no org pages cached")
        return
    print(f"org pages: {n}; parsed/found: {int(d.found.fillna(False).sum())}; reg_date {d.reg_date.notna().sum()}, "
          f"address {d.address_raw.notna().sum()}, house_key {d.address_house_key.notna().sum()}, "
          f"director {d.director_hash.notna().sum()}, founders>0 {(d.n_founders > 0).sum()} "
          f"(person {int(d.n_person_founders.sum())}, firm {int(d.n_firm_founders.sum())}), "
          f"phone {d.phone_hash.notna().sum()}, email {d.email_hash.notna().sum()}, "
          f"cadastre {d.cadastre_hash.notna().sum()}, founder_stirs>0 {(d.founder_stirs.str.len() > 0).sum()} -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["targets", "fetch", "parse", "orgtargets", "orgfetch", "orgparse"])
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    {"targets": targets, "fetch": lambda: fetch(a.limit), "parse": parse, "orgtargets": orgtargets,
     "orgfetch": lambda: orgfetch(a.limit), "orgparse": orgparse}[a.cmd]()


if __name__ == "__main__":
    main()
