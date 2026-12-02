"""Data access layer: mtime-cached parquet tables + derived, request-ready frames.

Files are resolved in DATA_DIR (default data/processed) with a per-file fallback to
data/demo. Every accessor re-checks the file mtime, so regenerated parquet files
(e.g. protocol_bids growing from 30 to 3,000 lots) are picked up without a restart.
"""
from __future__ import annotations

import os
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from .masking import alias_for, is_person, node_key

ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = ROOT / "data" / "demo"

RULE_KEYS = [
    "low_comp_no_drop",
    "captive_customer",
    "winner_never_discounts",
    "single_bidder",
    "repeat_pair",
    "drop_below_expected",
]


def data_dir() -> Path:
    p = Path(os.environ.get("DATA_DIR", "data/processed"))
    return p if p.is_absolute() else ROOT / p


def resolve(name: str) -> Path | None:
    for d in (data_dir(), DEMO_DIR):
        f = d / f"{name}.parquet"
        if f.exists():
            return f
    return None


# ---------------------------------------------------------------- text helpers
_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh",
    "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g",
    "ҳ": "h", "'": "", "‘": "", "’": "", "`": "", "ʻ": "", "ʼ": "", '"': " ", "«": " ", "»": " ",
    "“": " ", "”": " ",
}
_TR = str.maketrans(_CYR)
_WS = re.compile(r"\s+")


def fold(s: str) -> str:
    """Lowercase + Uzbek Cyrillic -> Latin + drop apostrophes/quotes (search key)."""
    return _WS.sub(" ", str(s).lower().translate(_TR)).strip()


def fold_series(s: pd.Series) -> pd.Series:
    """Vectorised fold() for a whole column."""
    return s.astype(str).str.lower().str.translate(_TR).str.replace(r"\s+", " ", regex=True)


_LEGAL = {
    "MCHJ", "MCHJXK", "OOO", "XK", "QK", "AJ", "AO", "LLC", "MCH", "J", "YTT", "YATT", "IP", "DM",
    "XF", "UK", "OAJ", "QMJ", "MAS", "ULIYATI", "CHEKLANGAN", "JAMIYATI", "LTD", "CO",
}


def norm_company(s: Any) -> str:
    """Normalised company key for matching bidder names to winner names."""
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return ""
    t = fold(s).upper()
    t = re.sub(r"[^0-9A-Z ]+", " ", t)
    toks = [w for w in t.split() if w not in _LEGAL]
    return " ".join(toks)


def clean_stir(s: Any) -> str:
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return ""
    return re.sub(r"\D", "", str(s))


# ---------------------------------------------------------------- cache core
class _Cache:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._raw: dict[str, tuple[float, Path, pd.DataFrame]] = {}
        self._derived: dict[str, tuple[tuple, Any]] = {}

    def table(self, name: str) -> pd.DataFrame | None:
        f = resolve(name)
        if f is None:
            return None
        m = f.stat().st_mtime
        with self._lock:
            hit = self._raw.get(name)
            if hit and hit[0] == m and hit[1] == f:
                return hit[2]
            df = pd.read_parquet(f)
            self._raw[name] = (m, f, df)
            return df

    def stamp(self, *names: str) -> tuple:
        out = []
        for n in names:
            f = resolve(n)
            out.append((str(f), f.stat().st_mtime if f else None))
        return tuple(out)

    def derived(self, key: str, deps: tuple[str, ...], build: Callable[[], Any]) -> Any:
        st = self.stamp(*deps)
        with self._lock:
            hit = self._derived.get(key)
            if hit and hit[0] == st:
                return hit[1]
            val = build()
            self._derived[key] = (st, val)
            return val

    def info(self) -> dict:
        out = {}
        for n in ("lot_scores", "protocol_bids", "protocol_lots", "etender_deals", "icppa_lots"):
            f = resolve(n)
            out[n] = {"path": _rel(f) if f else None,
                      "mtime": pd.Timestamp(f.stat().st_mtime, unit="s").isoformat() if f else None}
        return out


def _rel(f: Path) -> str:
    """Path relative to the repo when possible (DATA_DIR may live outside it, e.g. /data in Docker)."""
    try:
        return str(f.relative_to(ROOT))
    except ValueError:
        return str(f)


cache = _Cache()


# ---------------------------------------------------------------- lots frame
@dataclass
class Lots:
    df: pd.DataFrame                      # one row per deal, enriched
    alias_to_stir: dict[str, str] = field(default_factory=dict)
    name_to_stir: dict[str, str] = field(default_factory=dict)   # norm_company(name) -> stir


def _build_lots() -> Lots:
    raw = cache.table("lot_scores")
    if raw is None:
        raise FileNotFoundError("lot_scores.parquet not found in DATA_DIR or data/demo")
    d = raw.copy()
    for c in ("customer_stir", "winner_stir"):
        d[c] = d[c].map(clean_stir)
    for c in ("customer_name", "winner_name", "title", "lot_number", "reasons", "top_anomaly_feature"):
        if c in d:
            d[c] = d[c].fillna("").astype(str).str.strip()
    d["protocol_date"] = pd.to_datetime(d["protocol_date"])
    d["year"] = d["protocol_date"].dt.year
    d["month"] = d["protocol_date"].dt.strftime("%Y-%m")
    d["date_str"] = d["protocol_date"].dt.strftime("%Y-%m-%dT%H:%M:%S")

    alias_to_stir: dict[str, str] = {}
    for role in ("winner", "customer"):
        pairs = d[[f"{role}_name", f"{role}_stir"]].drop_duplicates()
        flags, aliases = {}, {}
        for name, stir in pairs.itertuples(index=False):
            p = is_person(name, stir)
            flags[(name, stir)] = p
            if p:
                a = alias_for(stir or name)
                aliases[(name, stir)] = a
                alias_to_stir[a] = stir or f"name:{name}"
        keys = list(zip(d[f"{role}_name"], d[f"{role}_stir"]))
        d[f"{role}_is_person"] = [flags[k] for k in keys]
        d[f"{role}_alias"] = [aliases.get(k, "") for k in keys]

    base = d["lot_number"] + " " + d["trade_id"].astype(str) + " " + d["customer_name"] + " " + d["title"]
    d["_q"] = fold_series(base + " " + d["winner_name"])
    masked_winner = np.where(d["winner_is_person"], d["winner_alias"], d["winner_name"])
    masked_cust = np.where(d["customer_is_person"], d["customer_alias"], d["customer_name"])
    d["_qm"] = (d["lot_number"] + " " + d["trade_id"].astype(str) + " " + pd.Series(masked_cust, index=d.index)
                + " " + d["title"] + " " + pd.Series(masked_winner, index=d.index))
    d["_qm"] = fold_series(d["_qm"])
    d["_amount"] = d["contract_amount"].fillna(0.0)

    # name -> stir map (most frequent stir per normalised winner name)
    w = d.loc[d["winner_stir"] != "", ["winner_name", "winner_stir"]].copy()
    uniq = w["winner_name"].drop_duplicates()
    w["k"] = w["winner_name"].map(dict(zip(uniq, uniq.map(norm_company))))
    w = w[w["k"] != ""]
    cnt = w.groupby(["k", "winner_stir"]).size().reset_index(name="n").sort_values("n", ascending=False)
    name_to_stir = cnt.drop_duplicates("k").set_index("k")["winner_stir"].to_dict()

    return Lots(df=d, alias_to_stir=alias_to_stir, name_to_stir=name_to_stir)


def lots() -> Lots:
    return cache.derived("lots", ("lot_scores",), _build_lots)


# ---------------------------------------------------------------- protocols
@dataclass
class Protocols:
    bids: pd.DataFrame          # enriched with key / stir / alias
    lots: pd.DataFrame          # protocol_lots indexed by trade_id
    trade_ids: set


def _build_protocols() -> Protocols:
    b = cache.table("protocol_bids")
    pl = cache.table("protocol_lots")
    L = lots()
    if b is None or len(b) == 0:
        empty = pd.DataFrame(columns=["trade_id", "bidder_name", "key", "stir"])
        return Protocols(bids=empty, lots=pd.DataFrame(), trade_ids=set())
    b = b.copy()
    b["bidder_name"] = b["bidder_name"].fillna("").astype(str).str.strip()
    b["key"] = b["bidder_name"].map(norm_company)
    exact: dict[str, str] = {}
    if pl is not None and len(pl):
        for nm_col, st_col in (("winner_name", "winner_stir"), ("reserve_name", "reserve_stir")):
            if nm_col in pl and st_col in pl:
                for nm, st in pl[[nm_col, st_col]].itertuples(index=False):
                    k, s = norm_company(nm), clean_stir(st)
                    if k and s:
                        exact[k] = s
    b["stir"] = [exact.get(k) or L.name_to_stir.get(k, "") for k in b["key"]]
    b["node_id"] = [s if s else node_key(k or n) for k, s, n in zip(b["key"], b["stir"], b["bidder_name"])]
    b["is_person"] = [is_person(n, s) for n, s in zip(b["bidder_name"], b["stir"])]
    b["alias"] = [alias_for(s or n) if p else "" for n, s, p in zip(b["bidder_name"], b["stir"], b["is_person"])]
    if "rank" in b:
        b["rank"] = pd.to_numeric(b["rank"], errors="coerce")
    plx = pl.drop_duplicates("trade_id").set_index("trade_id") if pl is not None and len(pl) else pd.DataFrame()
    return Protocols(bids=b, lots=plx, trade_ids=set(b["trade_id"].unique()))


def protocols() -> Protocols:
    return cache.derived("protocols", ("protocol_bids", "protocol_lots", "lot_scores"), _build_protocols)


# ---------------------------------------------------------------- population totals
def totals() -> dict | None:
    """Full-population totals (totals.json next to the lot_scores file in use).

    The demo snapshot holds all red lots plus a green sample, so shares computed from it would be wrong;
    totals.json carries the true figures. Returns None when the file is absent (then compute from data).
    """
    import json

    f = resolve("lot_scores")
    if f is None:
        return None
    p = f.parent / "totals.json"
    if not p.exists():
        return None

    def _load() -> dict | None:
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    key = f"totals:{p}"
    st = (str(p), p.stat().st_mtime)
    with cache._lock:
        hit = cache._derived.get(key)
        if hit and hit[0] == st:
            return hit[1]
        val = _load()
        cache._derived[key] = (st, val)
        return val


def population_totals() -> dict | None:
    """totals.json, but only when the loaded lot_scores is a sample (fewer rows than the population).

    If the file in use already holds every lot, figures computed from it are exact and newer than any
    totals.json written for an older model.
    """
    t = totals()
    if not t:
        return None
    try:
        n = len(lots().df)
    except FileNotFoundError:
        return t
    return t if n < int(t.get("lots_total", 0)) else None
