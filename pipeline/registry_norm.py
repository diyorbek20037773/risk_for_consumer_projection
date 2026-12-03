"""Normalisation + hashing rules for registry (orginfo.uz) org pages.

These rules are copied VERBATIM from the research session's link test (journalist-case lots) so that
both systems produce comparable link flags. Do not "improve" them without updating both sides.

Privacy: person names, phones and e-mails leave this module only as salted SHA-256 prefixes
(sha256(SALT + "|" + key)[:16]). SALT = env RISK_HASH_SALT -> MASK_SALT -> constant.
"""
from __future__ import annotations

import hashlib
import html
import os
import re

SALT = os.environ.get("RISK_HASH_SALT") or os.environ.get("MASK_SALT") or "tenderscan-demo"

TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "",
    "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
}
_TR = str.maketrans(TRANSLIT)
APOS_RE = re.compile(r"[ʻʼ'‘’`\"«»“”]")


def translit(s) -> str:
    return str(s or "").lower().translate(_TR)


def h(key: str | None) -> str | None:
    """Salted SHA-256 prefix; None for empty keys."""
    if not key:
        return None
    return hashlib.sha256(f"{SALT}|{key}".encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ persons / firms
def person_key(name) -> str:
    s = APOS_RE.sub("", translit(html.unescape(str(name or ""))))
    s = re.sub(r"(ogli|o g li|ugli|qizi|kizi)", " ", s)
    return " ".join(sorted(re.findall(r"[a-z]+", s)))


def person_parts(name) -> dict:
    """Kinship components (coordinator spec 2026-12-03). ASSUMPTION: orginfo prints names surname-first
    ("SURNAME GIVEN PATRONYMIC [O'G'LI|QIZI]"), as seen on the sample page."""
    s = APOS_RE.sub("", translit(html.unescape(str(name or ""))))
    s = re.sub(r"\bo g li\b", " ", s)
    toks = [t for t in re.findall(r"[a-z]+", s) if t not in {"ogli", "ugli", "qizi", "kizi"}]
    sur = toks[0] if toks else ""
    if sur.endswith(("ova", "eva")):
        sur = sur[:-1]
    elif sur.endswith("aya"):
        sur = sur[:-3] + "iy"
    given = toks[1] if len(toks) > 1 else ""
    pat = toks[2] if len(toks) > 2 else ""
    pat = re.sub(r"(ovich|evich|ovna|evna)$", "", pat)
    return {"surname_hash": h(sur), "given_hash": h(given), "patronymic_root_hash": h(pat)}


def kin_triple(name) -> str:
    p = person_parts(name)
    return ":".join(p[k] or "" for k in ("surname_hash", "given_hash", "patronymic_root_hash"))


def kinship(triples_a, triples_b) -> tuple[bool, bool]:
    """(parent_child, siblings) over any person pair of the two firms."""
    pc = sib = False
    for ta in triples_a or []:
        sa, ga, pa = ta.split(":")
        for tb in triples_b or []:
            sb, gb, pb = tb.split(":")
            if not sa or sa != sb:
                continue
            if (ga and ga == pb) or (gb and gb == pa):
                pc = True
            if pa and pa == pb and ga and gb and ga != gb:
                sib = True
    return pc, sib


_LEGAL_FORMS = ["mas'uliyati cheklangan jamiyati", "xorijiy korxona", "qo'shma korxona", "aksiyadorlik",
                "korxonasi", "jamiyati", "mchj", "ooo", "llc", "ltd", "duk", "aj", "xk", "qk"]


def firm_key(name) -> str:
    s = translit(html.unescape(str(name or "")))
    s = re.sub(r"[ʻʼ‘’`]", "'", s)  # unify apostrophes so the multi-word legal forms match
    for f in _LEGAL_FORMS:
        s = re.sub(r"\b" + re.escape(f) + r"\b", " ", s)
    s = APOS_RE.sub("", s)
    return "".join(re.findall(r"[a-z0-9]", s))


# Founder rows on orginfo are names only; the JSON-LD types every founder as "Person", even firms.
# Heuristic (OURS, not from the research session): a founder is a legal entity if the name has
# quotes/digits or an organisation word; otherwise a person.
_ORG_WORDS = re.compile(
    r"\b(mchj|ooo|oao|zao|ao|aj|xk|qk|duk|dk|dm|tif|mchj|llc|ltd|limited|inc|corp|corporation|company|co|gmbh|"
    r"jsc|ojsc|plc|sa|ag|bv|jamiyat\w*|korxona\w*|aksiyador\w*|davlat\w*|vazirlig\w*|qomita\w*|komitet\w*|"
    r"hokimiyat\w*|xokimiyat\w*|agentlig\w*|markaz\w*|kompaniya\w*|bank\w*|uyushma\w*|assotsiatsiya\w*|fond\w*|"
    r"universitet\w*|institut\w*|boshqarma\w*|birlashma\w*|unitar\w*|xolding\w*|holding\w*|group|grupp\w*|"
    r"obshestvo|predpriyatie|tovarishestvo|ministerstvo|respublika\w*|kengash\w*|federatsiya\w*|"
    r"palata\w*|trest|kombinat\w*|zavod\w*|fabrika\w*)\b")


_PLACEHOLDER = re.compile(
    r"^(aksiyador\w*|aktsioner\w*|aksioner\w*|akcioner\w*|kichik aksiyador\w*|minoritar\w*|jismoniy shaxs\w*|"
    r"fizicheskie litsa|fiz litsa|boshqa\w*|prochie|mehnat jamoasi|xodimlar|trudovoy kollektiv|"
    r"aksiyadorlar jamiyati|aktsionery)$")


def is_placeholder_founder(name) -> bool:
    """Generic founder labels ('AKSIYADORLAR' = shareholders, 'jismoniy shaxslar' = natural persons, ...)
    are not identifiable founders and must not create links (seen on orginfo, 2026-12-03)."""
    s = " ".join(re.findall(r"[a-z]+", APOS_RE.sub("", translit(html.unescape(str(name or ""))))))
    return bool(_PLACEHOLDER.match(s))


def is_firm_name(name) -> bool:
    raw = html.unescape(str(name or ""))
    if re.search(r"[\"«»“”]|\d", raw):
        return True
    s = APOS_RE.sub("", translit(raw))
    return bool(_ORG_WORDS.search(s)) or len(re.findall(r"[a-z]+", s)) > 5


def phone_key(p) -> str:
    d = re.sub(r"\D", "", str(p or ""))
    return d[-9:] if len(d) >= 7 else ""


def email_key(e) -> str:
    e = str(e or "").strip().lower()
    return e if "@" in e else ""


# ------------------------------------------------------------------ addresses
_ADDR_RULES = [
    (r"\b(ko.?chasi|kuchasi|ko.?cha|kucha|ulitsa|ul)\b\.?", " kuchasi "),
    (r"\b(uy|dom|d)\b\.?", " uy "),
    (r"\b(xonadon|kvartira|kv|xona)\b\.?", " xonadon "),
    (r"\b(mfy|mfi|mahallasi|mahalla)\b", " mfy "),
    (r"\b(shahri|shahar|sh|gorod|g)\b\.?", " shahar "),
    (r"\b(tumani|tuman|rayon|r n|rn)\b\.?", " tuman "),
    (r"\b(viloyati|viloyat|oblast|obl)\b\.?", " viloyat "),
    (r"\b(berk|tor) kuchasi\b", " torkuchasi "),
]


def addr_norm(a) -> str:
    s = APOS_RE.sub("", translit(html.unescape(str(a or ""))))
    s = re.sub(r"(\d+)\s*[-/]?\s*([a-z])\b", r"\1\2", s)
    s = re.sub(r"[.,;:()№#/-]", " ", s)
    for pat, rep in _ADDR_RULES:  # applied sequentially, verbatim
        s = re.sub(pat, rep, s)
    return re.sub(r"\s+", " ", s).strip()


STREET_ANCHORS = {"kuchasi", "torkuchasi", "massivi", "mavzesi", "kvartal", "shoh"}
STRUCT_SKIP = {"mfy", "tuman", "shahar", "viloyat", "uy", "xonadon", "qfy", "respublikasi"}
STRUCT_WORDS = STRUCT_SKIP | STREET_ANCHORS


_HOUSE_PATS = (r"\buy (\d+)([a-z])?\b", r"\b(\d+)([a-z])? uy\b", r"kuchasi (\d+)([a-z])?\b")


def house_alt(n: str) -> str | None:
    """Diagnostic only (NOT in the shared rules): '<n> uy' is tried before 'uy <n>', so that
    '2 uy 15 xonadon' gives house 2, not the flat number 15."""
    for pat in (_HOUSE_PATS[1], _HOUSE_PATS[0], _HOUSE_PATS[2]):
        m = re.search(pat, n)
        if m:
            return m.group(1)
    return None


def addr_parts(n: str) -> dict:
    house = letter = None
    for pat in _HOUSE_PATS:
        m = re.search(pat, n)
        if m:
            house, letter = m.group(1), m.group(2)
            break
    toks = n.split()
    street: list[str] = []
    ai = next((i for i, t in enumerate(toks) if t in STREET_ANCHORS), None)
    if ai is not None:
        before = [t for t in toks[max(0, ai - 2):ai] if t not in STRUCT_SKIP and not t[0].isdigit()]
        if before:
            street = before + [toks[ai]]
        else:
            after = []
            for t in toks[ai + 1:ai + 4]:
                if t in STRUCT_WORDS or t[0].isdigit():
                    break
                after.append(t)
            street = [toks[ai]] + after
        street = sorted(t for t in street if t != "kuchasi")
    core = re.sub(r"xonadon \S+", " ", n)
    core = re.sub(r"\b(\d+)[a-z]\b", r"\1", core)
    core = re.sub(r"\s+", " ", core).strip()
    district = None
    for anchor in ("tuman", "shahar"):
        if anchor in toks[1:]:
            district = toks[toks.index(anchor, 1) - 1]
            break
    return {"house": house, "house_letter": letter, "street": street, "core": core, "district": district}


def _fold(t: str) -> str:
    return t.translate(str.maketrans({"o": "a", "x": "h", "y": "i", "q": "k"}))


def street_match(a: list[str], b: list[str]) -> bool:
    fa = [_fold(t)[:5] for t in a if len(t) >= 4]
    fb = [_fold(t)[:5] for t in b if len(t) >= 4]
    return any(x == y for x in fa for y in fb)


def same_address_house(A: dict, B: dict) -> bool:
    """A/B: dicts with addr_norm, addr_core, addr_house, addr_street, addr_district."""
    if A.get("addr_norm") and A.get("addr_norm") == B.get("addr_norm"):
        return True
    if A.get("addr_house") and A.get("addr_core") and A.get("addr_core") == B.get("addr_core"):
        return True
    return bool(A.get("addr_house") and A.get("addr_house") == B.get("addr_house")
                and A.get("addr_district") and A.get("addr_district") == B.get("addr_district")
                and street_match(list(A.get("addr_street") or []), list(B.get("addr_street") or [])))
