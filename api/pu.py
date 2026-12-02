"""PU-learning pattern score (pu_scores.parquet, docs/pu_model.md) — shown ONLY as a rank.

pu_score is not calibrated (about half of random lots exceed 0.5), so it is never shown as a probability and
never sets qizil/yashil. The UI shows "AI naqsh o'xshashligi: eng yuqori X%", where X is the percentile among
the scored protocol lots. Ties (many lots sit exactly at 1.0) share the average rank, so a tied group is not
over-stated. "Top decile" for the Committee queue = score >= the 90th-percentile value (ties included).
"""
from __future__ import annotations

import math
import os

import pandas as pd

from .store import cache

PU_TOP = float(os.environ.get("PU_TOP_SHARE", "0.10"))


def _split(s: object) -> list[str]:
    from .i18n import uz_reason_cleanup

    if s is None or (isinstance(s, float) and math.isnan(s)):
        return []
    return [uz_reason_cleanup(x.strip(), None) for x in str(s).split(" | ") if x.strip()]


def _build() -> dict[int, dict]:
    p = cache.table("pu_scores")
    if p is None or len(p) == 0:
        return {}
    p = p.drop_duplicates("trade_id").copy()
    n = len(p)
    # average rank, descending: 1 = highest; ties share the midpoint
    pos = p["pu_score"].rank(ascending=False, method="average")
    thr = float(p["pu_score"].quantile(1 - PU_TOP))
    out = {}
    for tid, score, ps, reasons, checks in zip(p["trade_id"], p["pu_score"], pos, p["pu_reasons"], p["pu_checks"]):
        out[int(tid)] = {
            "score": float(score),
            "top_pct": max(1, int(math.ceil(float(ps) / n * 100))),
            "top": bool(score >= thr),
            "reasons": _split(reasons),
            "checks": _split(checks),
        }
    return out


def pu_map() -> dict[int, dict]:
    return cache.derived("pu_map", ("pu_scores",), _build)


def pu_view(trade_id: int) -> dict:
    """Public shape for the lot card. The raw score is deliberately not returned."""
    v = pu_map().get(int(trade_id))
    if not v:
        return {"available": False, "top_pct": None, "top": False, "reasons": [], "checks": []}
    return {"available": True, "top_pct": v["top_pct"], "top": v["top"], "reasons": v["reasons"], "checks": v["checks"],
            "n_scored": len(pu_map())}


def pu_stats() -> dict:
    m = pu_map()
    if not m:
        return {"n": 0, "top": 0, "tied_at_max": 0}
    s = pd.Series([v["score"] for v in m.values()])
    return {"n": len(m), "top": int(sum(v["top"] for v in m.values())), "tied_at_max": int((s >= s.max() - 1e-9).sum())}
