"""Pseudonymisation of individual entrepreneurs (YTT) and person names.

Deterministic: the same entity always maps to the same alias, so graph links and
company pages still work in mask mode. Salt comes from env MASK_SALT.
"""
from __future__ import annotations

import hashlib
import os
import re
from functools import lru_cache
from typing import Any

# YTT / ЯТТ / Я Т Т / YaTT / YATT / ИП / "yakka tartibdagi (tadbirkor)" (Latin & Cyrillic)
_PERSON_RE = re.compile(
    r"(?<![^\W\d_])(?:Y\.?\s?a?\.?\s?T\.?\s?T|Я\.?\s?Т\.?\s?Т|ИП)(?![^\W\d_])"
    r"|yakka\s+tartib|якка\s+тартиб|индивидуальн\w*\s+предприним",
    re.IGNORECASE,
)


def salt() -> str:
    return os.environ.get("MASK_SALT", "tenderscan-demo")


def _digits(s: Any) -> str:
    return re.sub(r"\D", "", "" if s is None else str(s))


def is_person(name: Any, stir: Any = None) -> bool:
    """True for individual entrepreneurs / natural persons.

    STIR rule: 9-digit TINs starting with 4, 5 or 6 belong to individuals; a
    14-digit identifier is a PINFL. Name rule: YTT / ЯТТ / ИП / yakka tartibdagi.
    """
    d = _digits(stir)
    if (len(d) == 9 and d[0] in "456") or len(d) == 14:
        return True
    n = "" if name is None else str(name)
    if n and n.lower() != "nan" and _PERSON_RE.search(n):
        return True
    return False


@lru_cache(maxsize=200_000)
def _hash(key: str, s: str) -> str:
    return hashlib.sha256((s + key).encode("utf-8")).hexdigest()[:6]


def alias_for(key: Any, prefix: str = "YTT-") -> str:
    return prefix + _hash(str(key).strip(), salt())


def node_key(key: str) -> str:
    """Stable id for a bidder without a known STIR (salted, 10 hex)."""
    return "n-" + hashlib.sha256((salt() + "|node|" + key).encode("utf-8")).hexdigest()[:10]
