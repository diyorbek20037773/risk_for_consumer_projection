"""Copy the extra artefacts the API needs into data/demo (masked, no commission names).

  python scripts/demo_extras.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from api.masking import alias_for, is_person  # noqa: E402

P, D = ROOT / "data" / "processed", ROOT / "data" / "demo"


def mask_name(x):
    return alias_for(x) if isinstance(x, str) and is_person(x) else x


def main() -> None:
    for f in ("protocol_lot_profiles.parquet", "protocol_commission_profiles.parquet", "graph_meta.json", "eda_summary.json",
              "pu_scores.parquet"):
        if (P / f).exists():
            shutil.copy(P / f, D / f)
    firms = pd.read_parquet(P / "protocol_firm_profiles.parquet")
    firms["firm"] = firms.firm.map(mask_name)
    firms.to_parquet(D / "protocol_firm_profiles.parquet", index=False)
    pairs = pd.read_parquet(P / "protocol_pair_profiles.parquet")
    if len(pairs):
        pairs["pair"] = pairs.pair.map(lambda p: " | ".join(mask_name(x) for x in p.split(" | ")))
        pairs["winner"] = pairs.winner.map(mask_name)
    pairs.to_parquet(D / "protocol_pair_profiles.parquet", index=False)
    rp = P / "refusal_pairs.parquet"
    if rp.exists():  # /guruhlar (refusal-chain groups) needs it offline; individuals masked
        r = pd.read_parquet(rp)
        for a, b in (("refuser", "refuser_name"), ("taker", "taker_name")):
            person = [is_person(n, s) for n, s in zip(r[b], r[a])]
            r.loc[person, b] = [alias_for(s if pd.notna(s) else n) for s, n in zip(r.loc[person, a], r.loc[person, b])]
            r.loc[person, a] = r.loc[person, b]
        r.to_parquet(D / "refusal_pairs.parquet", index=False)
    inn = P / "inn_profiles.parquet"
    if inn.exists():
        prof = pd.read_parquet(inn)
        person = [is_person(f, s) for f, s in zip(prof.firm, prof.stir)]
        prof.loc[person, "stir"] = None
        prof["firm"] = [alias_for(s if pd.notna(s) else f) if p else f for f, s, p in zip(prof.firm, prof.stir, person)]
        prof.to_parquet(D / "inn_profiles.parquet", index=False)
    print("demo extras written:", sorted(p.name for p in D.iterdir()))


if __name__ == "__main__":
    main()
