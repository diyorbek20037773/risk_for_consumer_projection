"""Build the offline demo snapshot in data/demo/ from data/processed/.

  python scripts/make_demo_snapshot.py [--green 3000] [--seed 42]

What goes in (same filenames as data/processed/, so the API can just point
DATA_DIR at data/demo):
  * lot_scores.parquet      - ALL red lots (risk_level == 'qizil') + a random
                              sample of green lots (seed 42) + every lot that
                              has a parsed protocol (richest lot cards).
  * etender_deals.parquet   - filtered to the selected trade_ids.
  * protocol_bids / protocol_lots / protocol_tech_scores.parquet
                            - filtered to the selected trade_ids (if present).
                              Free-text columns of tech scores are dropped.
  * icppa_lots.parquet      - xarid lots (region data), pseudonymised.
What is NOT included:
  * protocol_commission.parquet - commission members' names are personal data.

Pseudonymisation (the snapshot is committed to public repos):
  A (name, identifier) pair is treated as an individual when
    - the identifier is a 9-digit TIN starting with 4, 5 or 6, or a 14-digit
      PINFL, or
    - the name contains a sole-trader legal form (YTT, YaTT, ЯТТ, Я Т Т, ИП,
      "yakka tartibdagi"), or
    - the name contains a patronymic (…ovich, …ovna, …qizi, …o'g'li, …ович, …)
      i.e. it is (or embeds) a person's full name.
  Name and identifier are both replaced by YTT-<first 6 hex of
  sha256("tenderscan-demo" + key)>, where key is the identifier when present,
  otherwise the name. The same name always maps to the same alias across all
  files, so graph links keep working. The original name is also replaced
  inside other text columns of the same row (e.g. lot title).
"""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "demo"
SALT = "tenderscan-demo"
MAX_TOTAL_MB = 50

LEGAL_FORM_RE = re.compile(
    r"(\bY\.?\s?A?\.?\s?T\.?\s?T\b|\bЯ\.?\s?Т\.?\s?Т\b|\bИП\b|yakka\s+tartib|якка\s+тартиб)",
    re.IGNORECASE,
)
PATRONYMIC_RE = re.compile(
    r"(ovich|evich|ovna|evna|qizi|o['`ʻ’‘]?g['`ʻ’‘]?li|ugli|ogli"
    r"|ович|евич|овна|евна|қизи|кизи|ўғли|угли|уғли)\b",
    re.IGNORECASE,
)
ALIAS_RE = re.compile(r"^YTT-[0-9a-f]{6}$")

# (name column, identifier column or None) per file
PAIRS: dict[str, list[tuple[str, str | None]]] = {
    "lot_scores": [("winner_name", "winner_stir"), ("customer_name", "customer_stir")],
    "etender_deals": [("winner_name", "winner_stir"), ("customer_name", "customer_stir")],
    "icppa_lots": [("vendor", "vendorInn"), ("organ", "organInn")],
    "protocol_bids": [("bidder_name", None)],
    "protocol_lots": [("winner_name", "winner_stir"), ("reserve_name", "reserve_stir")],
    "protocol_tech_scores": [("bidder_name", None)],
}
DROP_COLS = {"protocol_tech_scores": ["value", "comment"]}


def _s(x) -> str:
    return "" if x is None or (isinstance(x, float) and pd.isna(x)) or x is pd.NA else str(x).strip()


def is_individual_id(stir: str) -> bool:
    d = stir.replace(" ", "")
    if not d.isdigit():
        return False
    return len(d) == 14 or (len(d) == 9 and d[0] in "456")


def is_individual_name(name: str) -> bool:
    return bool(name) and not ALIAS_RE.match(name) and bool(
        LEGAL_FORM_RE.search(name) or PATRONYMIC_RE.search(name)
    )


def alias(key: str) -> str:
    return "YTT-" + hashlib.sha256((SALT + key).encode("utf-8")).hexdigest()[:6]


def norm_name(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip().upper()


class Masker:
    def __init__(self) -> None:
        self.name_alias: dict[str, str] = {}  # normalised name -> alias
        self.alias_keys: dict[str, set[str]] = {}  # alias -> keys (collision check)
        self.masked_names: set[str] = set()
        self.masked_cells = 0

    def _alias_for(self, name: str, stir: str) -> str:
        key = stir.replace(" ", "") if stir else norm_name(name)
        if not stir and norm_name(name) in self.name_alias:
            return self.name_alias[norm_name(name)]
        a = alias(key)
        self.alias_keys.setdefault(a, set()).add(key)
        if name:
            self.name_alias.setdefault(norm_name(name), a)
        return a

    def learn(self, frames: dict[str, pd.DataFrame]) -> None:
        """First pass: map names that come with an identifier, so name-only
        tables (protocol bids) reuse the same alias."""
        for fname, df in frames.items():
            for ncol, icol in PAIRS.get(fname, []):
                if icol is None or ncol not in df or icol not in df:
                    continue
                for name, stir in zip(df[ncol].map(_s), df[icol].map(_s)):
                    if stir and name and (is_individual_id(stir) or is_individual_name(name)):
                        self._alias_for(name, stir)

    def apply(self, fname: str, df: pd.DataFrame) -> pd.DataFrame:
        df = df.drop(columns=[c for c in DROP_COLS.get(fname, []) if c in df.columns]).copy()
        text_cols = [c for c in df.columns if pd.api.types.is_string_dtype(df[c]) or df[c].dtype == object]
        for ncol, icol in PAIRS.get(fname, []):
            if ncol not in df:
                continue
            names = df[ncol].map(_s)
            stirs = df[icol].map(_s) if icol and icol in df else pd.Series("", index=df.index)
            hit = [
                (is_individual_id(st) if st else False) or is_individual_name(nm)
                for nm, st in zip(names, stirs)
            ]
            idx = df.index[hit]
            for i in idx:
                nm, st = names[i], stirs[i]
                a = self._alias_for(nm, st)
                if nm:
                    self.masked_names.add(norm_name(nm))
                    # scrub the original name from other text columns of this row
                    for c in text_cols:
                        if c in (ncol, icol):
                            continue
                        v = df.at[i, c]
                        if isinstance(v, str) and nm in v:
                            df.at[i, c] = v.replace(nm, a)
                df.at[i, ncol] = a
                if icol and icol in df:
                    df.at[i, icol] = a
                self.masked_cells += 1
        return df

    def collisions(self) -> int:
        return sum(1 for keys in self.alias_keys.values() if len(keys) > 1)


def verify(fname: str, df: pd.DataFrame) -> list[str]:
    """Return a list of residual personal-data problems (should be empty)."""
    problems = []
    for ncol, icol in PAIRS.get(fname, []):
        if ncol in df:
            bad = df[ncol].map(_s).map(is_individual_name)
            if bad.any():
                problems.append(f"{fname}.{ncol}: {int(bad.sum())} unmasked individual names")
        if icol and icol in df:
            bad = df[icol].map(_s).map(is_individual_id)
            if bad.any():
                problems.append(f"{fname}.{icol}: {int(bad.sum())} unmasked individual ids")
    return problems


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--green", type=int, default=3000, help="number of green lots to sample")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--no-protocol-lots", action="store_true",
                    help="do not force-include lots that have parsed protocols")
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    scores_path = args.src / "lot_scores.parquet"
    if not scores_path.exists():
        raise SystemExit(f"missing {scores_path} - run `python -m ml.engine` first")
    scores = pd.read_parquet(scores_path)

    def load(name: str) -> pd.DataFrame | None:
        p = args.src / f"{name}.parquet"
        return pd.read_parquet(p) if p.exists() else None

    proto_names = ["protocol_bids", "protocol_lots", "protocol_tech_scores"]
    protos = {n: load(n) for n in proto_names}
    proto_ids: set[int] = set()
    for df in protos.values():
        if df is not None and "trade_id" in df:
            proto_ids |= set(df["trade_id"].dropna().astype("int64"))

    # No fixed red share: take every lot the current model marks red.
    red = scores[scores["risk_level"] == "qizil"]
    green = scores[scores["risk_level"] != "qizil"]
    green_s = green.sample(n=min(args.green, len(green)), random_state=args.seed)
    with_proto = scores.iloc[0:0] if args.no_protocol_lots else scores[scores["trade_id"].isin(proto_ids)]
    lots = pd.concat([red, green_s, with_proto]).drop_duplicates(subset=["deal_id"]).sort_values("protocol_date")
    trade_ids = set(lots["trade_id"].astype("int64"))

    frames: dict[str, pd.DataFrame] = {"lot_scores": lots}
    deals = load("etender_deals")
    if deals is not None:
        frames["etender_deals"] = deals[deals["trade_id"].isin(trade_ids)]
    for n, df in protos.items():
        if df is not None:
            frames[n] = df[df["trade_id"].isin(trade_ids)]
    icppa = load("icppa_lots")
    if icppa is not None:
        frames["icppa_lots"] = icppa

    masker = Masker()
    masker.learn(frames)
    args.out.mkdir(parents=True, exist_ok=True)
    stale = args.out / "protocol_commission.parquet"
    if stale.exists():
        stale.unlink()

    problems: list[str] = []
    summary = []
    for name, df in frames.items():
        before = masker.masked_cells
        out_df = masker.apply(name, df.reset_index(drop=True))
        problems += verify(name, out_df)
        path = args.out / f"{name}.parquet"
        out_df.to_parquet(path, index=False, compression="zstd")
        summary.append((name, len(out_df), path.stat().st_size, masker.masked_cells - before))

    total = sum(s[2] for s in summary)
    print(f"Demo snapshot -> {args.out}")
    print(f"  lots: {len(red)} red + {len(green_s)} green sample (seed {args.seed}) "
          f"+ {len(with_proto)} with protocols -> {len(lots)} unique")
    print(f"  {'file':<28}{'rows':>8}{'size KB':>10}{'masked':>8}")
    for name, rows, size, masked in summary:
        print(f"  {name + '.parquet':<28}{rows:>8}{size / 1024:>10.1f}{masked:>8}")
    print(f"  total size: {total / 1024 / 1024:.2f} MB (limit {MAX_TOTAL_MB} MB)")
    print(f"  masked cells: {masker.masked_cells}, distinct masked names: {len(masker.masked_names)}, "
          f"alias collisions: {masker.collisions()}")
    print("  excluded: protocol_commission.parquet (personal data)")
    if problems:
        print("PERSONAL-DATA CHECK FAILED:")
        for p in problems:
            print("  -", p)
        raise SystemExit(1)
    print("  personal-data check: OK")
    if total > MAX_TOTAL_MB * 1024 * 1024:
        raise SystemExit(f"snapshot too large: {total / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
