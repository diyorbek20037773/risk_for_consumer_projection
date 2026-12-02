"""Lot-level features for the risk engine (v1, etender completed deals).

All history features use ONLY lots that happened before the current one
(expanding windows on date-sorted data), so a score is what the system
would have produced at award time — no look-ahead leakage.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Features fed to the anomaly model (all numeric, no NaN after build_features)
MODEL_FEATURES = [
    "price_drop", "drop_vs_expected", "n_participants", "log_start", "is_budget",
    "log_cust_prior_lots", "cust_prior_single_rate", "cust_prior_lowcomp_rate", "cust_prior_lowdrop_rate",
    "winner_share_at_customer", "log_pair_prior_wins", "log_winner_prior_wins",
    "winner_prior_lowdrop_rate", "log_winner_prior_customers",
]


def _prior_rate(group, col: str, d: pd.DataFrame, denom: pd.Series) -> pd.Series:
    """Share of earlier lots in the group with flag `col` set (current lot excluded)."""
    return (group[col].cumsum() - d[col]) / denom.replace(0, np.nan)


def build_features(deals: pd.DataFrame) -> pd.DataFrame:
    d = deals[(deals.currency == "Сум") & (deals.start_amount > 0) & (deals.contract_amount > 0)].copy()
    d = d.sort_values(["protocol_date", "deal_id"]).reset_index(drop=True)

    d["price_drop"] = d.price_drop.clip(-0.5, 1.0)
    d["log_start"] = np.log10(d.start_amount)
    d["is_budget"] = d.customer_type.fillna("").str.startswith("Budget").astype(int)
    d["single"] = (d.n_participants == 1).astype(int)
    d["low_comp"] = (d.n_participants <= 2).astype(int)
    d["lowdrop"] = (d.price_drop < 0.01).astype(int)

    # How far the price drop is from what is typical for this level of competition
    comp = d.n_participants.clip(upper=8)
    d["expected_drop"] = d.groupby(comp).price_drop.transform("median")
    d["drop_vs_expected"] = d.price_drop - d.expected_drop

    # Customer history (before this lot)
    gc = d.groupby("customer_stir")
    d["cust_prior_lots"] = gc.cumcount()
    d["cust_prior_single_rate"] = _prior_rate(gc, "single", d, d.cust_prior_lots)
    d["cust_prior_lowcomp_rate"] = _prior_rate(gc, "low_comp", d, d.cust_prior_lots)
    d["cust_prior_lowdrop_rate"] = _prior_rate(gc, "lowdrop", d, d.cust_prior_lots)

    # Customer -> winner pair history
    d["pair_prior_wins"] = d.groupby(["customer_stir", "winner_stir"]).cumcount()
    d["winner_share_at_customer"] = d.pair_prior_wins / d.cust_prior_lots.replace(0, np.nan)

    # Winner history
    gw = d.groupby("winner_stir")
    d["winner_prior_wins"] = gw.cumcount()
    d["winner_prior_lowdrop_rate"] = _prior_rate(gw, "lowdrop", d, d.winner_prior_wins)
    d["_first_pair"] = (d.pair_prior_wins == 0).astype(int)
    d["winner_prior_customers"] = gw["_first_pair"].cumsum() - d["_first_pair"]

    for c in ("cust_prior_lots", "pair_prior_wins", "winner_prior_wins", "winner_prior_customers"):
        d["log_" + c] = np.log1p(d[c])

    # No history -> neutral values (global medians); share with no history -> 0
    for c in ("cust_prior_single_rate", "cust_prior_lowcomp_rate", "cust_prior_lowdrop_rate", "winner_prior_lowdrop_rate"):
        d[c] = d[c].fillna(d[c].median())
    d["winner_share_at_customer"] = d.winner_share_at_customer.fillna(0.0)
    return d.drop(columns=["_first_pair"])
