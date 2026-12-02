"""Parse etender main-protocol PDFs ("Asosiy bayonnoma") into parquet tables.

Usage:
  python -m pipeline.protocols [--limit N] [--jobs 4]

Input : data/raw/etender/protocols/<trade_id>.pdf (downloaded by scraper.etender_protocols)
Output: data/processed/
  protocol_bids.parquet         one row per bidder per lot (prices, scores, qualification, rank)
  protocol_commission.parquet   one row per commission member per lot (+ vote)
  protocol_lots.parquet         one row per lot (eval method, winner/reserve, parse status)
  protocol_tech_scores.parquet  one row per bidder per technical criterion
  protocol_qualification.parquet one row per (lot, qualification requirement №N, bidder)
  protocol_products.parquet     one row per product line ("Xarid predmeti" tables)
  protocol_extras_status.parquet one row per lot: parse checks/errors for the two tables above

PDF layout (lang=2, Uzbek Latin; see .claude/skills/uzex-data/SKILL.md):
  page 1  header (Sana dd.mm.yyyy hh:mm), commission block (no ruling lines: role | F.I.Sh. |
          position | workplace columns), "Takliflarni baholash usuli – ...", "Min. ball: N",
          product tables (Tovar nomi ... Boshlang'ich narx, Valyuta)
  then    qualification tables per requirement (Ishtirokchi nomi | Baholash natijasi |
          Baholash turi | Sabab), technical score tables per criterion (Ishtirokchi nomi |
          Maks. bal | Ishtirokchi qiymati | Ishtirokchi bali | Baholash turi | Izoh | Доп.критерии),
          price table per product (Narx taklifi ...), price score table, "Bitim summasi" table
          (Narx QQS siz | QQS | Jami), final table (Malaka | Texnik | Narx | Mahalliy | Yakuniy |
          Taklif yuborilgan sana), winner + STIR text, "zahira g'olibi: NAME ( STIR )", votes table.
Tables can continue on the next page with or without a repeated header.
"""
from __future__ import annotations

import argparse
import re
import traceback
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "data" / "raw" / "etender" / "protocols"
OUT = ROOT / "data" / "processed"

APOS = "'‘’`ʻʼ"
_DATE_RE = re.compile(r"(\d{2}\.\d{2}\.\d{4})\s*(\d{2}:\d{2})?")


# ------------------------------------------------------------------ helpers
def clean_text(s) -> str:
    """Join wrapped cell text: newline after '-' joins without space, else space; collapse spaces."""
    if s is None:
        return ""
    s = str(s)
    s = re.sub(r"-\s*\n\s*", "-", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def clean_name(s) -> str:
    s = clean_text(s)
    s = s.replace("«", "").replace("»", "").replace('"', "").replace("“", "").replace("”", "")
    s = re.sub(r"\s+", " ", s).strip(" ,.")
    return s


def name_key(s) -> str:
    """Matching key robust to wrapping: uppercase, no quotes/apostrophes/whitespace/punctuation."""
    s = clean_name(s).upper()
    return re.sub(r"[\W_]+", "", s)


def to_num(s) -> float | None:
    if s is None:
        return None
    s = str(s)
    s = re.sub(r"[A-Za-zЀ-ӿ]", "", s)  # drop currency codes / letters
    s = re.sub(r"[\s ]", "", s).replace(",", ".")
    if not re.fullmatch(r"-?\d+(\.\d+)?", s):
        return None
    return float(s)


def to_dt(s):
    m = _DATE_RE.search(str(s or ""))
    if not m:
        return pd.NaT
    return pd.to_datetime(f"{m.group(1)} {m.group(2) or '00:00'}", format="%d.%m.%Y %H:%M", errors="coerce")


def low(s) -> str:
    return clean_text(s).lower()


# ------------------------------------------------------------ table walking
def classify(header: list) -> str | None:
    cells = [low(c) for c in header]
    c0 = cells[0] if cells else ""
    joined = " | ".join(cells)
    if c0.startswith("komissiya") and "ovoz" in joined:
        return "votes"
    if c0 == "narx taklifi":
        return "price"
    if c0.startswith("ishtirokchi nomi"):
        if "bitim summasi" in joined:
            return "deal_sum"
        if "malaka" in joined and "yakuniy" in joined:
            return "final"
        if "taklif etilgan yakuniy narx" in joined:
            return "price_score"
        if "maks" in joined:
            return "tech"
        if "baholash" in joined and "sabab" in joined:
            return "qual"
    if c0.startswith("tovar (ish, xizmat) nomi"):
        return "product"
    return None


def walk_tables(pdf) -> list[dict]:
    """All tables in document order with kind, header rows and data rows.

    A table without a recognised header that is the first table on its page and has the same
    column count as the previous table is treated as a continuation of the previous kind.
    """
    out: list[dict] = []
    all_headings: list[tuple[int, float, int]] = []  # (page, top, criterion_no) in document order
    for pno, page in enumerate(pdf.pages):
        tables = page.find_tables()
        all_headings += [(pno, top, no) for top, no in _criterion_headings(page)]
        for ti, t in enumerate(tables):
            rows = t.extract()
            if not rows:
                continue
            kind = classify(rows[0])
            ncols = len(rows[0])
            body = rows
            if kind is None and ti == 0 and out and out[-1]["ncols"] == ncols:
                kind = out[-1]["kind"]
                cont = True
            else:
                cont = False
            if kind in ("price", "price_score", "deal_sum") and not cont:
                # 2-3 header rows; data rows start where the first cell is a name and others numeric
                body = [r for r in rows[1:] if r and r[0] is not None and low(r[0]) != "ishtirokchi nomi"]
                body = [r for r in body if any(to_num(c) is not None for c in r[1:] if c)]
            elif kind is not None and not cont:
                body = rows[1:]
            # criterion = last "№N Talab" heading before this table (headings may sit at the
            # bottom of the previous page)
            crit = None
            for hp, htop, hno in all_headings:
                if (hp, htop) < (pno, t.bbox[1]):
                    crit = hno
            out.append({"kind": kind, "ncols": ncols, "header": rows[0], "rows": body,
                        "page": pno, "cont": cont, "crit": crit})
    return out


def _criterion_headings(page) -> list[tuple[float, int]]:
    words = page.extract_words()
    res = []
    for i, w in enumerate(words[:-1]):
        m = re.fullmatch(r"№(\d+)", w["text"])
        if m and words[i + 1]["text"].startswith("Talab"):
            res.append((w["top"], int(m.group(1))))
    return res


def kind_rows(tables: list[dict], kind: str) -> list[tuple[list, dict]]:
    """Data rows of one table kind across the whole document, as (row, table) pairs.

    Rows whose first cell (name) is empty are text continuations of the previous row (also across
    page breaks) and are merged into it.
    """
    merged: list[tuple[list, dict]] = []
    for t in tables:
        if t["kind"] != kind:
            continue
        for ri, r in enumerate(t["rows"]):
            r = [c if c is not None else "" for c in r]
            if not any(clean_text(c) for c in r):
                continue
            # first row on a new page that only carries wrapped text (name tail and/or comment, no
            # values) is the remainder of the row split by the page break
            if kind == "final":
                split_tail = ri == 0 and sum(bool(clean_text(c)) for c in r[1:]) <= 1
            else:
                split_tail = ri == 0 and len(r) > 1 and not clean_text(r[1])
            if merged and (not clean_text(r[0]) or split_tail):
                prev = merged[-1][0]
                for j, c in enumerate(r):
                    if j < len(prev) and clean_text(c):
                        prev[j] = (prev[j] + "\n" + c) if prev[j] else c
                continue
            if not clean_text(r[0]):
                continue
            merged.append((list(r), t))
    return merged


def col_index(header: list, *needles: str) -> int | None:
    for j, c in enumerate(header):
        lc = low(c)
        if all(n in lc for n in needles):
            return j
    return None


# ------------------------------------------------------------ commission
CELL_GAP = 6.0  # a horizontal gap wider than this between words on one line starts a new cell


def parse_commission_block(pdf) -> list[dict]:
    """Commission block on page 1 (may run onto page 2). It has no ruling lines, so:

    * role anchors = lines whose left-most chain of words starts with "Komissiya";
    * column starts (F.I.Sh. | position | workplace) are found by clustering the x0 of words that
      start a cell (column widths differ between PDFs, text is left-aligned);
    * every other word is assigned to the vertically nearest role anchor.
    The right-most column has no header in the PDF; it appears to be the member's workplace.
    """
    words: list[dict] = []
    yoff = 0.0
    y_start = y_end = None
    for page in pdf.pages[:3]:
        for w in page.extract_words(keep_blank_chars=False):
            w = {**w, "y": (w["top"] + w["bottom"]) / 2 + yoff, "ytop": w["top"] + yoff,
                 "ybot": w["bottom"] + yoff}
            if y_start is None:
                if w["text"].startswith("tarkibida"):
                    y_start = w["ybot"]
                continue
            if y_end is None and w["text"] in ("yildagi", "Takliflarni") and w["ytop"] > y_start:
                y_end = w["ytop"]
            words.append(w)
        if y_end is not None:
            break
        yoff += float(page.height)
    if y_start is None:
        return []
    words = [w for w in words if y_start + 0.5 < w["ytop"] and (y_end is None or w["ybot"] < y_end - 0.5)]
    # group into visual lines (tops within 3 pt; mixed fonts shift tops by ~1 pt)
    lines_all: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["ytop"], w["x0"])):
        if lines_all and w["ytop"] - lines_all[-1][0]["ytop"] <= 3:
            lines_all[-1].append(w)
        else:
            lines_all.append([w])
    lines_all = [sorted(ln, key=lambda w: w["x0"]) for ln in lines_all]
    if not lines_all:
        return []

    # role column: right edge learned from "Komissiya ..." chains (roles are right-aligned); then every
    # line with text inside the role column is an anchor (also catches e.g. "Kuzatuvchi" = observer).
    role_x1 = 0.0
    for ln in lines_all:
        for i, w in enumerate(ln):
            if w["text"].lower().startswith("komissiya") and w["x0"] < 250:
                chain = [w]
                for nxt in ln[i + 1:]:
                    if nxt["x0"] - chain[-1]["x1"] > CELL_GAP:
                        break
                    chain.append(nxt)
                role_x1 = max(role_x1, chain[-1]["x1"])
                break
    if not role_x1:
        return []
    anchors: list[tuple[float, str]] = []
    for ln in lines_all:
        rw = [w for w in ln if w["x1"] <= role_x1 + 1]
        if not rw:
            continue
        txt = " ".join(w["text"] for w in rw)
        y = sum(w["y"] for w in rw) / len(rw)
        if anchors and not txt[:1].isupper():  # wrapped role text -> continuation of previous role
            anchors[-1] = (anchors[-1][0], anchors[-1][1] + " " + txt)
        else:
            anchors.append((y, txt))
    if not anchors:
        return []

    # column starts from cell-start x0 clustering
    starts: list[float] = []
    for ln in lines_all:
        prev = None
        for w in ln:
            if w["x1"] <= role_x1 + 1:
                continue
            if prev is None or w["x0"] - prev["x1"] > CELL_GAP:
                starts.append(w["x0"])
            prev = w
    clusters: list[list[float]] = []
    for x in sorted(starts):
        if clusters and x - clusters[-1][-1] <= 3:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    min_hits = max(2, len(anchors) // 2)
    cols = [min(c) for c in clusters if len(c) >= min_hits][:3]
    if not cols:
        cols = [role_x1 + 1]
    names = ["full_name", "position", "workplace"]

    members = [{"role": t, "full_name": [], "position": [], "workplace": []} for _, t in anchors]
    for ln in lines_all:
        for w in ln:
            if w["x1"] <= role_x1 + 1:
                continue
            ci = max([k for k, c in enumerate(cols) if w["x0"] >= c - 1.5] or [0])
            i = min(range(len(anchors)), key=lambda k: abs(anchors[k][0] - w["y"]))
            members[i][names[ci]].append(w)

    def join(ws):
        ws = sorted(ws, key=lambda w: (round(w["y"]), w["x0"]))
        return clean_text(" ".join(w["text"] for w in ws)) or None

    return [{"role": m["role"], "full_name": join(m["full_name"]), "position": join(m["position"]),
             "workplace": join(m["workplace"])} for m in members]


# ------------------------------------------------------------ qualification requirements
# Requirement headings in the "Dastlabki malaka tanlovi qismi bo'yicha natijalar" section read
# "№N Talab. <text>" (with a dot; technical-criterion headings have no dot). Text is Uzbek Cyrillic
# in all 665 cached PDFs, sometimes Russian; Latin patterns are included defensively.
_CYR_FOLD = str.maketrans({"ҳ": "х", "қ": "к", "ў": "у", "ғ": "г", "ё": "е", "ʼ": "'", "‘": "'", "’": "'",
                           "ʻ": "'", "`": "'"})
def _has(t: str, *pats: str) -> bool:
    return any(p in t for p in pats)


def requirement_type(text) -> str:
    """Normalised category of a qualification requirement (first match wins)."""
    t = low(text).translate(_CYR_FOLD)
    if _has(t, "инсофсиз ижрочи", "недобросовестн", "insofsiz ijrochi"):
        return "unscrupulous_register"
    if _has(t, "мажбурий ижро", "принудительного исполнения", "majburiy ijro"):
        return "mib_court_debt"
    # tax word AND debt word: "Имтиёзли солиқ режимидаги ..." (preferential tax regime) is not tax debt
    if _has(t, "солик", "налог", "soliq") and _has(t, "карздор", "задолж", "qarzdor"):
        return "tax_debt"
    if _has(t, "банкрот", "bankrot"):
        return "bankruptcy"
    if _has(t, "конуний хукукка эга", "правоспособн", "qonuniy huquqqa ega"):
        return "legal_capacity"
    if _has(t, "лицензи", "litsenziya"):
        return "license"
    if _has(t, "ресурс", "resurs"):
        return "resources"
    return "other"


def requirement_texts(text: str) -> dict[int, str]:
    """{requirement_no: heading text} from the qualification section of the full page text."""
    m = re.search(r"Dastlabki malaka tanlovi", text)
    if not m:
        return {}
    sec = text[m.end():]
    end = re.search(r"Texnik qism bo.yicha|Narx qiymati:", sec)
    if end:
        sec = sec[:end.start()]
    out: dict[int, str] = {}
    for h in re.finditer(r"№(\d+)\s*Talab\.\s*(.*?)(?=\n\s*Baholash\s+Baholash|\n\s*Ishtirokchi nomi|\n№\d+\s*Talab|\Z)",
                         sec, re.S):
        out.setdefault(int(h.group(1)), clean_text(h.group(2)))
    return out


def parse_qualification(tables: list[dict], text: str, trade_id: int) -> list[dict]:
    texts = requirement_texts(text)
    rows = []
    for r, t in kind_rows(tables, "qual"):
        if len(r) < 4:
            continue
        res = clean_text(r[1])
        lr = res.lower()
        passed = False if lr.startswith("nomuvofiq") else True if lr.startswith("muvofiq") else None
        no = t["crit"]
        rtext = texts.get(no) if no is not None else None
        rows.append({"trade_id": trade_id, "requirement_no": no, "requirement_text": rtext,
                     "requirement_type": requirement_type(rtext) if rtext else "unknown",
                     "bidder_name": clean_name(r[0]), "result": res or None, "passed": passed,
                     "eval_type": clean_text(r[2]) or None, "reason": clean_text(r[3]) or None})
    return rows


# ------------------------------------------------------------ products ("Xarid predmeti")
# Each product is a 2-column label | value table; long lots have up to ~90 of them and a table can
# be split across a page break (the continuation is the first table on the next page, no header).
PRODUCT_FIELDS = [  # (label prefix on lowercase cell text, column)
    ("tovar (ish, xizmat)ning bir birlik", "unit_price"),
    ("tovar (ish, xizmat) nomi", "product_name"),
    ("batafsil", "details"),
    ("tovar soni", "quantity"),
    ("o", "unit"),  # "O'lchov birligi" (apostrophe variants) - checked after the others
    ("boshlang", "start_amount"),
    ("valyuta", "currency"),
]
_CODE_RE = re.compile(r"\b\d{2}\.\d{2}\.\d{2}\.\d{2,3}-\d{3,6}\b")


def _product_field(label: str) -> str | None:
    if not label:
        return None
    for prefix, col in PRODUCT_FIELDS:
        if col == "unit":
            if re.match(r"o.\s*lchov", label):
                return col
            continue
        if label.startswith(prefix):
            return col
    return None


def _qty(s) -> float | None:
    """Quantities below 1 are printed without the leading zero (",05"); values are rounded to 2 decimals
    in the PDF, so quantity x unit_price can differ slightly from start_amount."""
    s = clean_text(s)
    return to_num("0" + s if s.startswith(",") else s)


def parse_products(tables: list[dict], trade_id: int) -> list[dict]:
    lines: list[dict] = []
    last_field = None
    for t in tables:
        if t["kind"] != "product":
            continue
        rows = t["rows"] if t["cont"] else [t["header"]] + t["rows"]
        if not t["cont"]:
            lines.append({})
            last_field = None
        if not lines:
            lines.append({})
        for r in rows:
            r = [c if c is not None else "" for c in r]
            if not any(clean_text(c) for c in r):
                continue
            field = _product_field(low(r[0]))
            val = r[1] if len(r) > 1 else ""
            cur = lines[-1]
            if field is None:  # wrapped label tail ("ʼlumot") or empty label -> continues previous field
                field = last_field
                if field is None:
                    continue
                if clean_text(val):
                    cur[field] = (cur.get(field, "") + "\n" + val) if cur.get(field) else val
                continue
            if field in cur and clean_text(cur[field]) and field == "product_name":
                lines.append({})  # defensive: a new product without its own table
                cur = lines[-1]
            cur[field] = (cur.get(field, "") + "\n" + val) if cur.get(field) else val
            last_field = field
    out = []
    for i, ln in enumerate([ln for ln in lines if ln], 1):
        name, det = clean_text(ln.get("product_name")) or None, clean_text(ln.get("details")) or None
        code = _CODE_RE.search(f"{name or ''} {det or ''}")
        out.append({"trade_id": trade_id, "line_no": i, "product_name": name, "details": det,
                    "product_code": code.group(0) if code else None,
                    "quantity": _qty(ln.get("quantity")), "unit": clean_text(ln.get("unit")) or None,
                    "unit_price": to_num(ln.get("unit_price")), "start_amount": to_num(ln.get("start_amount")),
                    "currency": clean_text(ln.get("currency")) or None})
    return out


# ------------------------------------------------------------ main parser
def parse_pdf(path: Path) -> dict:
    trade_id = int(path.stem)
    lot = {"trade_id": trade_id, "parse_ok": False, "parse_error": None}
    bids: list[dict] = []
    commission: list[dict] = []
    tech: list[dict] = []
    with pdfplumber.open(path) as pdf:
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        tables = walk_tables(pdf)
        try:
            commission = parse_commission_block(pdf)
        except Exception as e:  # noqa: BLE001
            lot["parse_error"] = f"commission: {e}"

    # ---- lot header fields
    m = re.search(r"Sana\s+(\d{2}\.\d{2}\.\d{4}\s+\d{2}:\d{2})", text)
    lot["protocol_datetime"] = to_dt(m.group(1)) if m else pd.NaT
    m = re.search(r"baholash usuli\s*[–—-]\s*(.+)", text)
    lot["eval_method"] = clean_text(m.group(1)) if m else None
    m = re.search(r"Min\.\s*ball:\s*([\d.,]+)", text)
    lot["min_score"] = to_num(m.group(1)) if m else None
    m = re.search(r"ballar:\s*\n\s*Boshlang.ich narx\s+([\d\s.,]+?)\s*([A-Z]{3})", text)
    products = [t for t in tables if t["kind"] == "product"]
    if m:
        lot["start_amount"] = to_num(m.group(1))
        lot["currency"] = m.group(2)
    else:
        starts, cur = [], None
        for t in products:
            for r in [t["header"]] + t["rows"]:
                if low(r[0]).startswith("boshlang"):
                    starts.append(to_num(r[1]))
                if low(r[0]) == "valyuta":
                    cur = clean_text(r[1])
        lot["start_amount"] = sum(s for s in starts if s) if starts else None
        lot["currency"] = cur
    if lot.get("currency") is None:
        m = re.search(r"\nValyuta\s+([A-Z]{3})", text)
        lot["currency"] = m.group(1) if m else None
    lot["n_products"] = len(products) or None

    # ---- winner / reserve
    # Winner block: "g'olibni aniqladi:" NAME (may wrap) then an ID line. IDs: 9-digit STIR,
    # 14-digit PINFL, or foreign registration codes (e.g. 18-char Chinese USCC). Individual
    # entrepreneurs (YTT) are published WITHOUT an ID (privacy) -> winner_stir None.
    lot["winner_name"] = lot["winner_stir"] = lot["reserve_name"] = lot["reserve_stir"] = None
    m = re.search(r"g.olibni\s+aniqladi:\s*\n(.*?)(?=hamda zahira|Ovoz berishda|\Z)", text, re.S)
    if m:
        lines = [ln.strip() for ln in m.group(1).strip().split("\n") if ln.strip()]
        if lines and re.fullmatch(r"[0-9A-Z]{9,20}", lines[-1]) and sum(ch.isdigit() for ch in lines[-1]) >= 9:
            lot["winner_stir"] = lines.pop()
        lot["winner_name"] = clean_name(" ".join(lines)) or None
    m = re.search(r"zahira g.olibi:\s*(.*?)(?=Ovoz berishda|\Z)", text, re.S)
    if m:
        seg = clean_text(m.group(1))
        mm = re.fullmatch(r"(.*)\(\s*([0-9A-Za-z]*)\s*\)", seg)
        lot["reserve_name"] = clean_name(mm.group(1) if mm else seg) or None
        lot["reserve_stir"] = (mm.group(2) or None) if mm else None

    # ---- qualification reasons per bidder
    reason_crits: dict[str, dict[str, list]] = {}  # bidder -> reason text -> [criterion numbers]
    qual_fail: dict[str, bool] = {}
    names_display: dict[str, str] = {}
    for r, t in kind_rows(tables, "qual"):
        if len(r) < 4:
            continue
        k = name_key(r[0])
        names_display.setdefault(k, clean_name(r[0]))
        if low(r[1]).startswith("nomuvofiq"):
            qual_fail[k] = True
            why = clean_text(r[3]) or "(sabab ko'rsatilmagan)"
            crits = reason_crits.setdefault(k, {}).setdefault(why, [])
            if t["crit"] and t["crit"] not in crits:
                crits.append(t["crit"])
    reasons = {k: [(", ".join(f"№{c}" for c in cs) + ": " if cs else "") + why for why, cs in d.items()]
               for k, d in reason_crits.items()}

    # ---- deal sums (aggregate price per bidder)
    prices: dict[str, dict] = {}
    for r, _t in kind_rows(tables, "deal_sum"):
        if len(r) < 4:
            continue
        k = name_key(r[0])
        names_display.setdefault(k, clean_name(r[0]))
        prices[k] = {"price_no_vat": to_num(r[1]), "vat": to_num(r[2]), "price_total": to_num(r[3])}
    # per-product price tables: bid in its ORIGINAL currency (non-residents may bid in USD etc.;
    # "Bitim summasi" is already converted to the lot currency)
    orig: dict[str, dict] = {}
    for r, _t in kind_rows(tables, "price"):
        if len(r) < 3:
            continue
        k = name_key(r[0])
        names_display.setdefault(k, clean_name(r[0]))
        o = orig.setdefault(k, {"bid_currency": None, "bid_no_vat_orig": 0.0, "bid_vat_orig": 0.0})
        cm = re.search(r"\b([A-Z]{3})\b", str(r[1]))
        if cm:
            o["bid_currency"] = cm.group(1)
        o["bid_no_vat_orig"] += to_num(r[1]) or 0.0
        o["bid_vat_orig"] += to_num(r[2]) or 0.0
    # per-product tables can be missed/split on long multi-product lots: keep the original-currency
    # sum only when it is verifiable (same currency and equal to the deal sum) or single-product
    single = len([t for t in tables if t["kind"] == "product"]) <= 1
    for k, o in orig.items():
        same_cur = o["bid_currency"] in (None, lot.get("currency"))
        ref = prices.get(k, {}).get("price_no_vat")
        ok = single if not same_cur else (ref is None or abs(o["bid_no_vat_orig"] - ref) <= max(1.0, 0.001 * ref))
        if not ok:
            o["bid_no_vat_orig"] = o["bid_vat_orig"] = None
    if not prices:  # fallback: per-product price tables (summed), only valid for same-currency bids
        for k, o in orig.items():
            if o["bid_currency"] in (None, lot.get("currency")):
                prices[k] = {"price_no_vat": o["bid_no_vat_orig"], "vat": o["bid_vat_orig"],
                             "price_total": o["bid_no_vat_orig"] + o["bid_vat_orig"]}

    # ---- price score table: applied preference (extra signal)
    pref: dict[str, float | None] = {}
    hdr = next((t["header"] for t in tables if t["kind"] == "price_score" and not t["cont"]), None)
    j = col_index(hdr, "preferensiya") if hdr else None
    if j is not None:
        for r, _t in kind_rows(tables, "price_score"):
            if len(r) > j:
                pref[name_key(r[0])] = to_num(r[j])

    # ---- final table
    hdr0 = next((t["header"] for t in tables if t["kind"] == "final" and not t["cont"]), None)
    final_rows = [(hdr0, r) for r, _t in kind_rows(tables, "final")]

    for hdr, r in final_rows:
        k = name_key(r[0])
        name = names_display.get(k) or clean_name(r[0])
        cells = [clean_text(c) for c in r]
        failed = any("olmagan" in c.lower() for c in cells[1:]) or any(
            c.lower().startswith("nomuvofiq") for c in cells[1:])
        jm, jt = col_index(hdr, "malaka"), col_index(hdr, "texnik")
        jp, jl = col_index(hdr, "narx"), col_index(hdr, "mahalliy")
        jf, jd = col_index(hdr, "yakuniy"), col_index(hdr, "taklif")

        def g(j):
            return cells[j] if j is not None and j < len(cells) else ""

        sub = None
        for c in cells[1:]:
            if _DATE_RE.search(c):
                sub = to_dt(c)
        qualified = (not failed) and not qual_fail.get(k, False)
        if failed:
            # disqualified rows are shifted in the PDF -> don't trust positional scores
            tech_s = price_s = local_s = final_s = None
        else:
            tech_s, price_s, local_s, final_s = to_num(g(jt)), to_num(g(jp)), to_num(g(jl)), to_num(g(jf))
        reason = "; ".join(reasons.get(k, [])) or None
        if not qualified and reason is None:
            reason = "Final table: " + ", ".join(sorted({c for c in cells[1:] if "olmagan" in c.lower()
                                                         or c.lower().startswith("nomuvofiq")})) or None
        bid = {"trade_id": trade_id, "bidder_name": name, "bidder_key": k,
               **prices.get(k, {"price_no_vat": None, "vat": None, "price_total": None}),
               **orig.get(k, {"bid_currency": None, "bid_no_vat_orig": None, "bid_vat_orig": None}),
               "preference": pref.get(k),
               "tech_score": tech_s, "price_score": price_s, "local_bonus": local_s, "final_score": final_s,
               "submitted_at": sub, "qualified": qualified, "disqualify_reason": reason,
               "qualification_result": g(jm) or None}
        bids.append(bid)

    # bidders that appear in price/qual tables but not in the final table (should be rare)
    seen = {b["bidder_key"] for b in bids}
    for k in list(prices) + list(names_display):
        if k not in seen:
            seen.add(k)
            bids.append({"trade_id": trade_id, "bidder_name": names_display.get(k, k), "bidder_key": k,
                         **prices.get(k, {"price_no_vat": None, "vat": None, "price_total": None}),
                         **orig.get(k, {"bid_currency": None, "bid_no_vat_orig": None, "bid_vat_orig": None}),
                         "preference": pref.get(k), "tech_score": None, "price_score": None,
                         "local_bonus": None, "final_score": None, "submitted_at": pd.NaT,
                         "qualified": not qual_fail.get(k, False),
                         "disqualify_reason": "; ".join(reasons.get(k, [])) or None,
                         "qualification_result": None})

    # ---- rank, winner, reserve
    wk, rk = name_key(lot["winner_name"]), name_key(lot["reserve_name"])

    def same(a, b):
        return bool(a and b) and (a == b or a.startswith(b) or b.startswith(a))

    for b in bids:
        b["is_winner"] = same(b["bidder_key"], wk)
        b["is_reserve"] = same(b["bidder_key"], rk)
    if bids:
        df = pd.DataFrame(bids)
        sc = df["final_score"].where(df["qualified"])
        df["rank"] = sc.rank(ascending=False, method="min")
        bids = df.to_dict("records")

    # ---- commission votes
    votes: dict[str, dict] = {}
    for r, _t in kind_rows(tables, "votes"):
        if len(r) < 4:
            continue
        votes[name_key(r[1])] = {"role": clean_text(r[0]), "full_name": clean_text(r[1]),
                                 "vote": clean_text(r[2]) or None, "vote_date": to_dt(r[3]),
                                 "vote_comment": clean_text(r[4]) if len(r) > 4 else None}
    com_rows = []
    used = set()
    for c in commission:
        k = name_key(c["full_name"])
        v = votes.get(k, {})
        used.add(k)
        com_rows.append({"trade_id": trade_id, **c, "vote": v.get("vote"), "vote_date": v.get("vote_date", pd.NaT),
                         "vote_comment": v.get("vote_comment")})
    for k, v in votes.items():
        if k not in used:
            com_rows.append({"trade_id": trade_id, "role": v["role"], "full_name": v["full_name"],
                             "position": None, "workplace": None, "vote": v["vote"], "vote_date": v["vote_date"],
                             "vote_comment": v["vote_comment"]})

    # ---- technical scores
    for r, t in kind_rows(tables, "tech"):
        if len(r) < 6:
            continue
        tech.append({"trade_id": trade_id, "criterion_no": t["crit"], "bidder_name": clean_name(r[0]),
                     "max_score": to_num(r[1]), "value": clean_text(r[2]) or None, "score": to_num(r[3]),
                     "eval_type": clean_text(r[4]) or None, "comment": clean_text(r[5]) or None})

    # tech tables may truncate long names differently -> map to the bidder name used in bids
    bid_names = [(name_key(b["bidder_name"]), b["bidder_name"]) for b in bids]
    for row in tech:
        tk = name_key(row["bidder_name"])
        hit = next((n for k, n in bid_names if same(k, tk)), None)
        if hit:
            row["bidder_name"] = hit

    # ---- qualification results per requirement and product lines (new tables; failures here are
    # recorded in `extras` and never change the existing outputs)
    extras = {"trade_id": trade_id, "qual_error": None, "products_error": None}
    qual: list[dict] = []
    try:
        qual = parse_qualification(tables, text, trade_id)
        for row in qual:  # same bidder name as protocol_bids (joinable on trade_id + bidder_name)
            qk = name_key(row["bidder_name"])
            hit = next((n for k, n in bid_names if same(k, qk)), None)
            if hit:
                row["bidder_name"] = hit
    except Exception as e:  # noqa: BLE001
        extras["qual_error"] = f"{type(e).__name__}: {e}"
    products: list[dict] = []
    try:
        products = parse_products(tables, trade_id)
    except Exception as e:  # noqa: BLE001
        extras["products_error"] = f"{type(e).__name__}: {e}"
    extras.update(_extras_checks(qual, products, lot, len(bids)))

    # ---- status
    lot["n_bidders_parsed"] = len(bids)
    lot["n_commission_parsed"] = len(com_rows)
    problems = []
    if not bids:
        problems.append("no bidders")
    if not final_rows:
        problems.append("no final table")
    if not lot["winner_name"]:
        problems.append("no winner")
    elif not any(b["is_winner"] for b in bids):
        problems.append("winner not matched to bidder")
    if bids and not any(pd.notna(b["price_no_vat"]) for b in bids):
        problems.append("no prices")
    if not com_rows:
        problems.append("no commission")
    if problems:
        lot["parse_error"] = "; ".join(filter(None, [lot["parse_error"]] + problems))
    lot["parse_ok"] = not problems
    for b in bids:
        b.pop("bidder_key", None)
    return {"lot": lot, "bids": bids, "commission": com_rows, "tech": tech, "qual": qual, "products": products,
            "extras": extras}


def _extras_checks(qual: list[dict], products: list[dict], lot: dict, n_bids: int) -> dict:
    """Consistency checks for the new tables -> protocol_extras_status row."""
    n_req = len({q["requirement_no"] for q in qual})
    n_qb = len({name_key(q["bidder_name"]) for q in qual})
    qual_problems, qual_warn = [], []
    if not qual:
        qual_problems.append("no qualification rows")
    else:
        if any(q["requirement_no"] is None for q in qual):
            qual_problems.append("requirement_no missing")
        if any(q["requirement_text"] is None for q in qual):
            qual_problems.append("requirement_text missing")
        if any(q["passed"] is None for q in qual):
            qual_problems.append("result not Muvofiq/Nomuvofiq")
        # warnings only: some PDFs genuinely list fewer bidders under a requirement, and
        # protocol_bids may contain split/duplicate bidder rows
        if len(qual) != n_req * n_qb:
            qual_warn.append(f"warn: rows {len(qual)} != requirements {n_req} x qual bidders {n_qb}")
        if n_bids and n_qb != n_bids:
            qual_warn.append(f"warn: qual bidders {n_qb} != protocol_bids rows {n_bids}")
    s = [p["start_amount"] for p in products]
    psum = sum(x for x in s if x is not None) if products else None
    ref = lot.get("start_amount")
    match = None
    if psum is not None and ref is not None and pd.notna(ref):
        match = abs(psum - ref) <= max(1.0, 1e-6 * abs(ref))
    prod_problems = []
    if not products:
        prod_problems.append("no product lines")
    else:
        if any(x is None for x in s):
            prod_problems.append("line start_amount missing")
        if match is False:
            prod_problems.append("sum != lot start_amount")
        if any(not p["product_name"] or not p["currency"] for p in products):
            prod_problems.append("line product_name/currency missing")
    return {"n_requirements": n_req, "n_qual_rows": len(qual), "qual_ok": not qual_problems,
            "qual_problems": "; ".join(qual_problems + qual_warn) or None,
            "n_product_lines": len(products), "products_sum": psum, "lot_start_amount": ref,
            "products_sum_match": match, "products_ok": not prod_problems,
            "products_problems": "; ".join(prod_problems) or None}


BID_COLS = ["trade_id", "bidder_name", "price_no_vat", "vat", "price_total", "bid_currency", "bid_no_vat_orig",
            "bid_vat_orig", "preference", "tech_score",
            "price_score", "local_bonus", "final_score", "submitted_at", "qualified", "qualification_result",
            "disqualify_reason", "rank", "is_winner", "is_reserve"]
COM_COLS = ["trade_id", "role", "full_name", "position", "workplace", "vote", "vote_date", "vote_comment"]
LOT_COLS = ["trade_id", "protocol_datetime", "eval_method", "min_score", "start_amount", "currency", "n_products",
            "winner_name", "winner_stir", "reserve_name", "reserve_stir", "n_bidders_parsed",
            "n_commission_parsed", "parse_ok", "parse_error"]
TECH_COLS = ["trade_id", "criterion_no", "bidder_name", "max_score", "value", "score", "eval_type", "comment"]
QUAL_COLS = ["trade_id", "requirement_no", "requirement_text", "requirement_type", "bidder_name", "result",
             "passed", "eval_type", "reason"]
PRODUCT_COLS = ["trade_id", "line_no", "product_name", "details", "product_code", "quantity", "unit",
                "unit_price", "start_amount", "currency"]
EXTRAS_COLS = ["trade_id", "qual_ok", "n_requirements", "n_qual_rows", "qual_problems", "qual_error",
               "products_ok", "n_product_lines", "products_sum", "lot_start_amount", "products_sum_match",
               "products_problems", "products_error"]


def _safe_parse(f: Path) -> dict:
    try:
        return parse_pdf(f)
    except Exception as e:  # noqa: BLE001 - one bad PDF must not kill the run
        tid = int(f.stem) if f.stem.isdigit() else None
        err = f"{type(e).__name__}: {e} | {traceback.format_exc(limit=2)[-300:]}"
        return {"lot": {"trade_id": tid, "parse_ok": False, "parse_error": err},
                "bids": [], "commission": [], "tech": [], "qual": [], "products": [],
                "extras": {"trade_id": tid, "qual_ok": False, "products_ok": False, "qual_error": err,
                           "products_error": err}}


def run(limit: int | None = None, jobs: int = 1) -> dict[str, pd.DataFrame]:
    files = sorted(PDF_DIR.glob("*.pdf"), key=lambda p: p.stem)
    if limit:
        files = files[:limit]
    lots, bids, com, tech, qual, prods, extras = [], [], [], [], [], [], []
    if jobs > 1:  # local CPU only (no network)
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            results = ex.map(_safe_parse, files, chunksize=8)
    else:
        results = map(_safe_parse, files)
    for i, res in enumerate(results, 1):
        lots.append(res["lot"])
        bids += res["bids"]
        com += res["commission"]
        tech += res["tech"]
        qual += res.get("qual", [])
        prods += res.get("products", [])
        extras.append(res.get("extras", {"trade_id": res["lot"].get("trade_id")}))
        if i % 200 == 0:
            print(f"parsed {i}/{len(files)}")
    dfs = {
        "protocol_lots": pd.DataFrame(lots).reindex(columns=LOT_COLS),
        "protocol_bids": pd.DataFrame(bids).reindex(columns=BID_COLS),
        "protocol_commission": pd.DataFrame(com).reindex(columns=COM_COLS),
        "protocol_tech_scores": pd.DataFrame(tech).reindex(columns=TECH_COLS),
        "protocol_qualification": pd.DataFrame(qual).reindex(columns=QUAL_COLS),
        "protocol_products": pd.DataFrame(prods).reindex(columns=PRODUCT_COLS),
        "protocol_extras_status": pd.DataFrame(extras).reindex(columns=EXTRAS_COLS),
    }
    q = dfs["protocol_qualification"]
    q["requirement_no"] = q["requirement_no"].astype("Int64")
    q["passed"] = q["passed"].astype("boolean")
    dfs["protocol_products"]["line_no"] = dfs["protocol_products"]["line_no"].astype("Int64")
    for c in ["qual_ok", "products_ok", "products_sum_match"]:
        dfs["protocol_extras_status"][c] = dfs["protocol_extras_status"][c].astype("boolean")
    for c in ["n_requirements", "n_qual_rows", "n_product_lines"]:
        dfs["protocol_extras_status"][c] = dfs["protocol_extras_status"][c].astype("Int64")
    b = dfs["protocol_bids"]
    for c in ["qualified", "is_winner", "is_reserve"]:
        b[c] = b[c].astype("boolean")
    b["submitted_at"] = pd.to_datetime(b["submitted_at"])
    dfs["protocol_commission"]["vote_date"] = pd.to_datetime(dfs["protocol_commission"]["vote_date"])
    dfs["protocol_lots"]["protocol_datetime"] = pd.to_datetime(dfs["protocol_lots"]["protocol_datetime"])
    dfs["protocol_lots"]["parse_ok"] = dfs["protocol_lots"]["parse_ok"].astype("boolean")
    return dfs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--jobs", type=int, default=1, help="parallel parser processes (CPU only)")
    a = ap.parse_args()
    dfs = run(a.limit, a.jobs)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, df in dfs.items():
        df.to_parquet(OUT / f"{name}.parquet", index=False)
        print(f"{name}: {len(df)} rows -> {OUT / (name + '.parquet')}")
    lots = dfs["protocol_lots"]
    ok = lots["parse_ok"].fillna(False).sum()
    print(f"parse_ok: {ok}/{len(lots)} ({ok / max(len(lots), 1):.1%})")
    bad = lots[~lots["parse_ok"].fillna(False)]
    for _, r in bad.head(20).iterrows():
        print(f"  {r.trade_id}: {r.parse_error}")
    ex = dfs["protocol_extras_status"]
    n = max(len(ex), 1)
    for col, label in [("qual_ok", "qualification"), ("products_ok", "products"),
                       ("products_sum_match", "product sum == lot start_amount")]:
        k = int(ex[col].fillna(False).sum())
        print(f"{label}: {k}/{len(ex)} ({k / n:.1%})")


if __name__ == "__main__":
    main()
