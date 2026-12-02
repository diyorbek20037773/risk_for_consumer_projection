"""First exploratory data analysis (EDA v1).

  python scripts/eda.py

Prints distributions that decide which signals are feasible and which lots
deserve protocol (bid-level) collection.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
pd.set_option("display.width", 200, "display.max_columns", 20, "display.max_colwidth", 45)


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def etender() -> None:
    d = pd.read_parquet(P / "etender_deals.parquet")
    print("=" * 30, "ETENDER (completed deals)", "=" * 30)
    print(f"rows={len(d):,}  date range: {d.protocol_date.min():%Y-%m-%d} .. {d.protocol_date.max():%Y-%m-%d}")
    print("currency:", d.currency.value_counts().head(4).to_dict())
    print("customer_type:", d.customer_type.value_counts().to_dict())
    uzs = d[d.currency.str.contains("Сум|So'm|UZS", case=False, na=False)]
    print(f"\nn_participants distribution (UZS lots, n={len(uzs):,}):")
    vc = uzs.n_participants.clip(upper=6).value_counts().sort_index()
    print(pd.DataFrame({"lots": vc, "share": (vc / vc.sum()).map(pct)}).rename(index={6: "6+"}))
    pdp = uzs.price_drop
    print("\nprice_drop quantiles:", pdp.quantile([.1, .25, .5, .75, .9]).round(4).to_dict())
    print("share price_drop < 1%:", pct((pdp < 0.01).mean()), "| == 0:", pct((pdp.abs() < 1e-9).mean()))
    for n in (1, 2, 3):
        s = uzs[uzs.n_participants == n].price_drop
        print(f"  n_participants={n}: median drop={s.median():.4f}, share<1%={pct((s < 0.01).mean())}")
    print("\nsum of contracts (mlrd so'm):", round(uzs.contract_amount.sum() / 1e9, 1))

    # winner concentration per customer
    g = uzs.groupby("customer_stir")
    cust = pd.DataFrame({"lots": g.size(), "name": g.customer_name.first()})
    top = uzs.groupby(["customer_stir", "winner_stir"]).size().rename("wins").reset_index()
    top = top.sort_values("wins", ascending=False).drop_duplicates("customer_stir").set_index("customer_stir")
    cust["top_winner_share"] = top.wins / cust.lots
    big = cust[cust.lots >= 10]
    print(f"\ncustomers: {len(cust):,}; with >=10 lots: {len(big):,}")
    print("  share of those where one supplier won >50% of lots:", pct((big.top_winner_share > .5).mean()))
    print("  winners distinct:", uzs.winner_stir.nunique())

    pairs = uzs.groupby(["customer_stir", "winner_stir"]).agg(
        wins=("deal_id", "size"), customer=("customer_name", "first"), winner=("winner_name", "first"),
        amount_mln=("contract_amount", lambda s: round(s.sum() / 1e6, 1)))
    print("\nmost repeated customer->winner pairs:")
    print(pairs.sort_values("wins", ascending=False).head(10).reset_index(drop=True))

    multi = uzs[uzs.n_participants >= 2]
    print(f"\nlots with >=2 participants (protocol candidates): {len(multi):,}")
    print(f"  of which 2-3 participants: {len(multi[multi.n_participants <= 3]):,}")


def icppa() -> None:
    d = pd.read_parquet(P / "icppa_lots.parquet")
    print("\n" + "=" * 30, "ICPPA (portal lots)", "=" * 30)
    print(f"rows={len(d):,}  date range: {d.date.min():%Y-%m-%d} .. {d.date.max():%Y-%m-%d}")
    t = d.groupby("purchaseType").agg(lots=("lotId", "size"),
                                       has_vendor=("vendorInn", lambda s: pct((s.fillna("") != "").mean())),
                                       has_contract=("contractSumma", lambda s: pct(s.notna().mean())),
                                       median_drop=("price_drop", "median"))
    print(t)
    print("\nplatforms:", d.platformName.value_counts().to_dict())
    print("lotStatus:", d.lotStatus.value_counts().to_dict())
    print("top regions:", d.regionName.value_counts().head(5).to_dict())

    # purchase splitting: same customer + vendor + day + product code, >=2 lots
    c = d[(d.vendorInn.fillna("") != "") & d.contractSumma.notna()]
    key = ["organInn", "vendorInn", "date", "enktCodes"]
    grp = c.groupby(key).agg(n=("lotId", "size"), total_som=("contractSumma_som", "sum"),
                             organ=("organ", "first"), vendor=("vendor", "first"),
                             ptype=("purchaseType", "first")).reset_index()
    split = grp[grp.n >= 2]
    print(f"\nsplit-purchase candidates (same customer+vendor+day+product, >=2 lots): {len(split):,} groups,"
          f" {int(split.n.sum()):,} lots")
    print(split.ptype.value_counts().to_dict())
    print(split.sort_values("n", ascending=False).head(8)[["n", "total_som", "ptype", "date", "enktCodes"]])


if __name__ == "__main__":
    etender()
    icppa()
