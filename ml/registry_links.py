"""Winner <-> reserve-winner registry links for large protocol lots (start >= 500 mln UZS).

  python -m ml.registry_links     # -> data/processed/registry_links.parquet (+ _summary.json)

Inputs: protocol_lots.parquet (winner_stir, reserve_stir), registry_org.parquet (orginfo org pages,
persons/phones/e-mails as salted hashes only), etender_deals.parquet (protocol_date fallback),
data/raw/etender/protocols/_targets.csv (group labels; target lots without a PDF -> no_protocol).

Link definitions follow the research session's journalist-case test verbatim (see pipeline/registry_norm.py),
so rates are comparable. Output is a risk signal for review, never a finding of a violation.

Flags (only on status == "evaluated"; NA otherwise):
  same_founder      person-founder hash sets intersect
  same_director     director hashes equal
  cross_role        A.director in B.person_founders or B.director in A.person_founders
  founder_chain     legal-entity founder hash sets intersect, or A's firm key in B's legal-entity founders
                    (or vice versa), or A's STIR in B's resolved founder_stirs (or vice versa)
  same_address_house, same_phone, same_email, same_cadastre
  any_link          any of the above
  reg_within_30d    |reg_date A - reg_date B| <= 30 days
  new_winner        0 <= protocol_date - winner reg_date < 180 days
  any_link_plus_new any_link | reg_within_30d | new_winner
  kin_parent_child, kin_siblings, kinship   heuristic, kept OUT of any_link (reported separately)
  same_address_house_alt  diagnostic only (house number taken before flat number), NOT in any_link
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pandas as pd

from pipeline.registry_norm import kinship, same_address_house

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
OUT = P / "registry_links.parquet"
BIG = 500_000_000
LEGAL = re.compile(r"^[23]\d{8}$")
LINK_FLAGS = ["same_founder", "same_director", "cross_role", "founder_chain", "same_address_house",
              "same_phone", "same_email", "same_cadastre"]
EXTRA_FLAGS = ["reg_within_30d", "new_winner", "any_link_plus_new", "kin_parent_child", "kin_siblings",
               "kinship", "same_address_house_alt"]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n == 0:
        return (math.nan, math.nan, math.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - hw), min(1.0, c + hw))


def _set(x) -> set:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return set()
    return {v for v in list(x) if v}


def _eq(a, b) -> bool:
    return bool(a) and isinstance(a, str) and a == b


def _pair(A: dict, B: dict, pdate) -> dict:
    fa, fb = _set(A["founder_hashes"]), _set(B["founder_hashes"])
    ffa, ffb = _set(A["founder_firm_hashes"]), _set(B["founder_firm_hashes"])
    fsa, fsb = _set(A.get("founder_stirs")), _set(B.get("founder_stirs"))
    r = {
        "same_founder": bool(fa & fb),
        "same_director": _eq(A["director_hash"], B["director_hash"]),
        "cross_role": (bool(A["director_hash"]) and A["director_hash"] in fb)
                      or (bool(B["director_hash"]) and B["director_hash"] in fa),
        "founder_chain": bool(ffa & ffb)
                         or (bool(A["firm_key_hash"]) and A["firm_key_hash"] in ffb)
                         or (bool(B["firm_key_hash"]) and B["firm_key_hash"] in ffa)
                         or A["stir"] in fsb or B["stir"] in fsa,
        "same_address_house": same_address_house(A, B),
        "same_phone": _eq(A["phone_hash"], B["phone_hash"]),
        "same_email": _eq(A["email_hash"], B["email_hash"]),
        "same_cadastre": _eq(A.get("cadastre_hash"), B.get("cadastre_hash")),
    }
    r["any_link"] = any(r[k] for k in LINK_FLAGS)
    ra, rb = A["reg_date"], B["reg_date"]
    r["reg_within_30d"] = bool(pd.notna(ra) and pd.notna(rb) and abs((ra - rb).days) <= 30)
    r["new_winner"] = bool(pd.notna(ra) and pd.notna(pdate) and 0 <= (pdate - ra).days < 180)
    r["any_link_plus_new"] = r["any_link"] or r["reg_within_30d"] or r["new_winner"]
    pc, sib = kinship(A["kin_triples"], B["kin_triples"])
    r["kin_parent_child"], r["kin_siblings"], r["kinship"] = pc, sib, pc or sib
    alt = dict(A, addr_house=A.get("addr_house_alt")), dict(B, addr_house=B.get("addr_house_alt"))
    r["same_address_house_alt"] = same_address_house(*alt)
    return r


def build() -> pd.DataFrame:
    lots = pd.read_parquet(P / "protocol_lots.parquet")
    org = pd.read_parquet(P / "registry_org.parquet") if (P / "registry_org.parquet").exists() else pd.DataFrame()
    nf_path = RAW / "registry" / "_org_notfound.csv"
    notfound = set(pd.read_csv(nf_path, dtype=str).stir) if nf_path.exists() else set()
    tg = pd.read_csv(RAW / "etender" / "protocols" / "_targets.csv").drop_duplicates("trade_id", keep="last")
    group = dict(zip(tg.trade_id, tg.group))
    deals = pd.read_parquet(P / "etender_deals.parquet", columns=["trade_id", "protocol_date", "start_amount", "currency"])
    deals = deals.drop_duplicates("trade_id").set_index("trade_id")
    O = {}
    for r in (org.to_dict("records") if len(org) else []):
        for c in ("founder_hashes", "founder_firm_hashes", "founder_stirs", "kin_triples", "addr_street"):
            v = r.get(c)
            r[c] = [] if v is None or (isinstance(v, float) and math.isnan(v)) else list(v)
        O[r["stir"]] = r

    big = lots[(lots.currency == "UZS") & (lots.start_amount >= BIG)].copy()
    rows = []
    for L in big.to_dict("records"):
        tid = int(L["trade_id"])
        pdate = L["protocol_datetime"] if pd.notna(L["protocol_datetime"]) else deals.protocol_date.get(tid)
        w = str(L["winner_stir"]) if pd.notna(L["winner_stir"]) else ""
        rs = str(L["reserve_stir"]) if pd.notna(L["reserve_stir"]) else ""
        base = {"trade_id": tid, "group": group.get(tid, "other"), "protocol_date": pdate,
                "start_amount": L["start_amount"], "winner_stir": w or None, "reserve_stir": rs or None}
        has_res_name = isinstance(L["reserve_name"], str) and L["reserve_name"].strip() != ""
        if not L["parse_ok"]:
            st = "no_protocol"
        elif not has_res_name and not rs:
            st = "no_reserve"
        elif not w or not rs:
            st = "no_stir_printed"
        elif not (LEGAL.match(w) and LEGAL.match(rs)):
            st = "reserve_or_winner_not_legal_entity"
        elif w == rs:
            st = "same_firm"
        elif any(s not in O and s not in notfound for s in (w, rs)):
            st = "registry_not_fetched"
        elif any(s in notfound or not bool(O.get(s, {}).get("found")) for s in (w, rs)):
            st = "registry_not_found"
        else:
            st = "evaluated"
        base["status"] = st
        if st == "evaluated":
            base.update(_pair(O[w], O[rs], pd.Timestamp(pdate) if pd.notna(pdate) else pd.NaT))
        rows.append(base)
    # big target lots (new groups) whose protocol was not downloaded / not parsed
    have = set(big.trade_id) | set(lots.trade_id)
    for tid, g in group.items():
        if g.startswith("big_") and tid not in have:
            d = deals.loc[tid] if tid in deals.index else None
            rows.append({"trade_id": int(tid), "group": g, "status": "no_protocol",
                         "protocol_date": d.protocol_date if d is not None else pd.NaT,
                         "start_amount": d.start_amount if d is not None else None})
    df = pd.DataFrame(rows)
    df["evaluated"] = (df.status == "evaluated").astype(int)
    for c in LINK_FLAGS + ["any_link"] + EXTRA_FLAGS:
        if c not in df:
            df[c] = pd.NA
        df[c] = df[c].astype("boolean")
    return df


def summarise(df: pd.DataFrame) -> dict:
    out = {}
    for g, sub in [("all_big", df)] + list(df.groupby("group")):
        ev = sub[sub.evaluated == 1]
        n = len(ev)
        s = {"lots": int(len(sub)), "status": sub.status.value_counts().to_dict(), "evaluated": n}
        for c in ["any_link"] + LINK_FLAGS + EXTRA_FLAGS:
            k = int(ev[c].fillna(False).sum())
            p, lo, hi = wilson(k, n)
            s[c] = {"k": k, "rate": None if n == 0 else round(p, 4),
                    "ci95": None if n == 0 else [round(lo, 4), round(hi, 4)]}
        out[g] = s
    return out


def main() -> None:
    df = build()
    df.to_parquet(OUT, index=False)
    summ = summarise(df)
    (P / "registry_links_summary.json").write_text(json.dumps(summ, indent=2, ensure_ascii=False, default=str),
                                                   encoding="utf-8")
    print(f"{len(df)} rows -> {OUT}")
    for g, s in summ.items():
        a = s["any_link"]
        print(f"[{g}] lots={s['lots']} evaluated={s['evaluated']} any_link={a['k']} rate={a['rate']} ci95={a['ci95']}"
              f" | kinship={s['kinship']['k']} any_link_plus_new={s['any_link_plus_new']['k']}")
        print("    status:", s["status"])
        print("    flags:", {c: s[c]["k"] for c in LINK_FLAGS + EXTRA_FLAGS})


if __name__ == "__main__":
    main()
