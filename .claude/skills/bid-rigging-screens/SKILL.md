---
name: bid-rigging-screens
description: Formulas, thresholds, data requirements and code snippets for bid-rigging screens (OECD and academic literature — price drop, single-bidder share, HHI, co-bidding Jaccard, bid rotation, market sharing, cover bidding CV/RD/skewness/kurtosis, name similarity). Use when implementing or explaining any screening signal.
---
# Bid-rigging screens

Thresholds below are **starting heuristics** to be calibrated on our data distribution (use percentiles); state that in docs.

## Lot-level screens (need only lots table)
| Screen | Formula | Red flag (initial) |
|---|---|---|
| Price drop | `d = (start − contract) / start` | `d < 0.01` with `n_participants ≤ 2` |
| Single/low competition | `n_participants == 1` or `== 2` | share per customer/category above P90 |
| Round contract | contract amount within 0.5% of start | combined with low competition |

```python
lots["price_drop"] = (lots.start_amount - lots.contract_amount) / lots.start_amount
lots["low_comp"] = lots.n_participants <= 2
```

## Market structure (customer / category level)
- **HHI** of winners per customer: `HHI = Σ s_i²` where `s_i` = winner's share of contract amount (0–1 scale → 0–1; ×10000 for classic). Flag > 0.25 (2500).
- **Top supplier share** per customer; flag > 0.5 with ≥ 5 lots.

```python
s = lots.groupby(["customer_stir","winner_stir"]).contract_amount.sum()
share = s / s.groupby(level=0).transform("sum")
hhi = (share**2).groupby(level=0).sum()
```

## Pair / group screens (need bidders table)
- **Co-bid count** `c(a,b)` = lots where both bid.
- **Jaccard** `J(a,b) = c(a,b) / |L_a ∪ L_b|`. Flag `J > 0.5` and `c ≥ 5`.
- **Win asymmetry within pair**: of co-bid lots, share won by a vs b; "never beat each other" = loser in pair never wins vs that partner while partner always wins → cover bidding pattern; balanced alternation → rotation.
- **Bid rotation index** (group G over time-ordered co-bid lots): number of winner changes / (n − 1); high alternation + every member wins roughly equally + few outside winners → rotation. Also entropy of winner distribution within group.
- **Market sharing**: in group G, each member wins mostly at distinct customers/regions; measure `mean over members of max share of wins in a single customer/region` and low overlap between members' winning territories.

## Cover bidding (need losing bid prices — verify availability!)
For a lot with bids `b_1 ≤ b_2 ≤ … ≤ b_n` (n ≥ 3 for some screens):
- **Coefficient of variation** `CV = std(b) / mean(b)` — low CV (e.g. < 0.03) suggests coordination.
- **Relative distance** `RD = (b_2 − b_1) / std(b_losers)` where std over losing bids — RD > 1 suggests winner separated from tightly clustered cover bids.
- **Spread** `(b_n − b_1) / b_1`.
- **Skewness**, **kurtosis** of bids (scipy.stats) — high kurtosis / negative skew flagged in literature (Imhof, Karagök, Rutz 2018; Huber & Imhof 2019).
- **Diff to 2nd**: `(b_2 − b_1)/b_1` very small but consistent across many lots for the same pair → cover.

```python
from scipy.stats import skew, kurtosis
def bid_screens(b):
    b = np.sort(np.asarray(b, float)); losers = b[1:]
    return dict(cv=b.std(ddof=1)/b.mean(), spread=(b[-1]-b[0])/b[0],
                rd=(b[1]-b[0])/losers.std(ddof=1) if len(losers)>1 and losers.std(ddof=1)>0 else np.nan,
                skew=skew(b), kurt=kurtosis(b))
```

## Requisite / name similarity
- Normalise names (lowercase, strip legal forms: "MChJ", "OOO", "XK", "YTT", quotes, punctuation), then RapidFuzz `token_set_ratio` ≥ 90 among co-bidders.
- Same address / phone / director (only if data available). Same STIR prefix is NOT evidence.

## References
- OECD (2009/2025) Guidelines for Fighting Bid Rigging in Public Procurement.
- Imhof, Karagök, Rutz (2018) "Screening for bid rigging — does it work?" J. Competition Law & Economics.
- Huber & Imhof (2019) "Machine learning with screens for detecting bid-rigging cartels", IJIO.
- Conley & Decarolis (2016) "Detecting bidders groups in collusive auctions", AEJ: Micro.
(Add exact citations to `docs/sources.md` when used in the pitch.)
