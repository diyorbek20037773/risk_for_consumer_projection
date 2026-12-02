"""Regions for the Uzbekistan map (/api/regions).

lot_scores has no region, so each etender customer is mapped to a region through xarid.icppa.uz:
customer_stir == organInn, taking the region with the most icppa lots for that organInn (only ~0.4% of
customers appear in more than one region). Customers not found in icppa are reported as "unmapped".
District centres: map/geo/districts.json ("<region>|<district key>" -> [lat, lng]); the key logic is
ported from map/reference/geo.py.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from . import i18n as I
from .store import ROOT, cache, clean_stir, lots

router = APIRouter(prefix="/api/regions", tags=["regions"])

# All 15 regionName values seen in icppa_lots (the empty one stays unmapped).
REGION_CODES: dict[str, str] = {
    "Toshkent shahri": "tashkent-city",
    "Samarqand viloyati": "samarkand",
    "Qoraqalpog'iston Respublikasi": "karakalpakstan",
    "Qashqadaryo viloyati": "kashkadarya",
    "Toshkent viloyati": "tashkent",
    "Farg'ona viloyati": "fergana",
    "Surxondaryo viloyati": "surkhandarya",
    "Jizzax viloyati": "jizzakh",
    "Buxoro viloyati": "bukhara",
    "Namangan viloyati": "namangan",
    "Navoiy viloyati": "navoi",
    "Andijon viloyati": "andijan",
    "Xorazm viloyati": "khorezm",
    "Sirdaryo viloyati": "syrdarya",
}

NAMES: dict[str, dict[str, str]] = {
    "tashkent-city": {"uz": "Toshkent shahri", "ru": "г. Ташкент", "en": "Tashkent city"},
    "tashkent": {"uz": "Toshkent viloyati", "ru": "Ташкентская область", "en": "Tashkent region"},
    "samarkand": {"uz": "Samarqand viloyati", "ru": "Самаркандская область", "en": "Samarkand region"},
    "karakalpakstan": {"uz": "Qoraqalpog'iston Respublikasi", "ru": "Республика Каракалпакстан", "en": "Republic of Karakalpakstan"},
    "kashkadarya": {"uz": "Qashqadaryo viloyati", "ru": "Кашкадарьинская область", "en": "Kashkadarya region"},
    "fergana": {"uz": "Farg'ona viloyati", "ru": "Ферганская область", "en": "Fergana region"},
    "surkhandarya": {"uz": "Surxondaryo viloyati", "ru": "Сурхандарьинская область", "en": "Surkhandarya region"},
    "jizzakh": {"uz": "Jizzax viloyati", "ru": "Джизакская область", "en": "Jizzakh region"},
    "bukhara": {"uz": "Buxoro viloyati", "ru": "Бухарская область", "en": "Bukhara region"},
    "namangan": {"uz": "Namangan viloyati", "ru": "Наманганская область", "en": "Namangan region"},
    "navoi": {"uz": "Navoiy viloyati", "ru": "Навоийская область", "en": "Navoi region"},
    "andijan": {"uz": "Andijon viloyati", "ru": "Андижанская область", "en": "Andijan region"},
    "khorezm": {"uz": "Xorazm viloyati", "ru": "Хорезмская область", "en": "Khorezm region"},
    "syrdarya": {"uz": "Sirdaryo viloyati", "ru": "Сырдарьинская область", "en": "Syrdarya region"},
}
UNMAPPED = {"uz": "Hudud aniqlanmagan", "ru": "Регион не определён", "en": "Region not identified"}


def norm_region_name(s: object) -> str:
    """Normalise apostrophe variants so "Farg‘ona" and "Farg'ona" match."""
    return re.sub(r"[ʻʼ‘’`]", "'", str(s or "")).strip()


# ---------------------------------------------------------------- district keys (ported from geo.py)
_CITY = re.compile(r"\b(sh|sh\.|shahar|shahri|shaxar|shaxri|city)\b\.?")
_SUFFIX = re.compile(r"\b(tumani|tuman)\b")


def district_key(name: str) -> str:
    text = (name or "").lower().replace("_", " ")
    text = re.sub(r"[ʻʼ'‘’`\"]", "", text)
    city = bool(_CITY.search(text))
    text = _SUFFIX.sub(" ", _CITY.sub(" ", text))
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return f"{text}#city" if city else text


@lru_cache(maxsize=1)
def district_centres() -> dict[str, list[float]]:
    for p in (ROOT / "web" / "public" / "geo" / "districts.json", ROOT / "map" / "geo" / "districts.json"):
        if p.exists():
            try:
                return dict(json.loads(p.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
    return {}


# icppa spelling -> geoBoundaries key (same district, different transliteration). Only existing keys
# are referenced; districts with no geoBoundaries centre (e.g. Ko'kdala) stay unmatched and are reported.
DISTRICT_ALIASES: dict[str, str] = {
    "tashkent-city|shayxontoxur": "shayxontohur", "tashkent-city|sirgali": "sergeli",
    "tashkent-city|yangihayot": "yangixayot",
    "tashkent|olmaliq#city": "olmalik#city", "tashkent|chirchiq#city": "chirchik#city",
    "tashkent|pskent": "piskent", "tashkent|qiyichirchiq": "quyichirchiq",
    "samarkand|qoshrabot": "qushrabot", "samarkand|pastdargom": "pastdorgom", "samarkand|tayloq": "toyloq",
    "karakalpakstan|moynoq": "muynak", "karakalpakstan|qanlikol": "qonlikol",
    "karakalpakstan|taxtakopir": "taxtakupir", "karakalpakstan|bozatov": "bozatau",
    "fergana|sox": "sux",
    "surkhandarya|shorchi": "shurchi", "surkhandarya|muzrabot": "muzrabod",
    "jizzakh|sharof rashidov": "jizzax",  # Jizzax tumani was renamed Sharof Rashidov tumani
    "andijan|izboskan": "izbosgan", "andijan|marxamat": "marhamat",
    "khorezm|xazorasp": "xozarasp",
    "syrdarya|xovos": "xavost", "syrdarya|boyovut": "bayaut",
}


def district_centre(region_code: str, district: str) -> list[float] | None:
    centres = district_centres()
    key = district_key(district)
    key = DISTRICT_ALIASES.get(f"{region_code}|{key}", key)
    found = centres.get(f"{region_code}|{key}")
    if found is None and key.endswith("#city"):
        found = centres.get(f"{region_code}|{key[:-5]}")
    if found is None and not key.endswith("#city"):
        found = centres.get(f"{region_code}|{key}#city")
    return found


# ---------------------------------------------------------------- customer -> region
def _build_customer_region() -> dict[str, str]:
    ic = cache.table("icppa_lots")
    if ic is None or len(ic) == 0:
        return {}
    df = pd.DataFrame({"inn": ic["organInn"].map(clean_stir), "region": ic["regionName"].map(norm_region_name)})
    df["code"] = df["region"].map({norm_region_name(k): v for k, v in REGION_CODES.items()})
    df = df[(df["inn"] != "") & df["code"].notna()]
    cnt = df.groupby(["inn", "code"]).size().reset_index(name="n").sort_values("n", ascending=False)
    return cnt.drop_duplicates("inn").set_index("inn")["code"].to_dict()


def customer_region() -> dict[str, str]:
    return cache.derived("customer_region", ("icppa_lots",), _build_customer_region)


def region_of_lots() -> pd.Series:
    """Region code per lot_scores row (index-aligned), '' when unmapped."""
    def build():
        cr = customer_region()
        d = lots().df
        return d["customer_stir"].map(cr).fillna("")
    return cache.derived("lot_region", ("icppa_lots", "lot_scores"), build)


def unmatched_region_names() -> list[str]:
    ic = cache.table("icppa_lots")
    if ic is None:
        return []
    known = {norm_region_name(k) for k in REGION_CODES}
    vals = {norm_region_name(x) for x in ic["regionName"].dropna().unique()}
    return sorted(v for v in vals if v and v not in known)


# ---------------------------------------------------------------- endpoints
@router.get("")
def regions():
    d = lots().df
    reg = region_of_lots()
    red = d["risk_level"] == "qizil"
    amt = d["_amount"]
    g = pd.DataFrame({"code": reg, "red": red, "amt": amt}).groupby("code").agg(
        total=("red", "size"), red=("red", "sum"), amount=("amt", "sum"))
    lang = I.cur()
    out = {}
    for code in NAMES:
        if code in g.index:
            r = g.loc[code]
            total, nred, amount = int(r["total"]), int(r["red"]), float(r["amount"])
        else:
            total, nred, amount = 0, 0, 0.0
        out[code] = {"name": NAMES[code][lang], "total": total, "red": nred,
                     "red_share": (nred / total) if total else 0.0, "amount": amount}
    un = g.loc[""] if "" in g.index else None
    mapped = int(sum(v["total"] for v in out.values()))
    return {
        "regions": out,
        "unmapped": {"name": UNMAPPED[lang], "total": int(un["total"]) if un is not None else 0,
                     "red": int(un["red"]) if un is not None else 0},
        "coverage": mapped / len(d) if len(d) else 0.0,
        "unmatched_region_names": unmatched_region_names(),
        "model_note": "vaqtinchalik baseline",
    }


@router.get("/{code}/districts")
def districts(code: str, limit: int = Query(200, ge=1, le=500)):
    if code not in NAMES:
        raise HTTPException(404, "Hudud topilmadi")
    ic = cache.table("icppa_lots")
    if ic is None:
        return {"code": code, "districts": [], "unmatched": []}
    sub = ic[ic["regionName"].map(norm_region_name).map({norm_region_name(k): v for k, v in REGION_CODES.items()}) == code]
    counts = sub["districtName"].fillna("").map(str).value_counts()
    out, unmatched = [], []
    for name, n in counts.items():
        if not name.strip():
            continue
        c = district_centre(code, name)
        if c is None:
            unmatched.append({"district": name, "lots": int(n)})
            continue
        out.append({"district": name, "key": district_key(name), "lat": c[0], "lng": c[1], "lots": int(n)})
    return {"code": code, "name": NAMES[code][I.cur()], "districts": out[:limit], "unmatched": unmatched,
            "source": "xarid.icppa.uz"}
