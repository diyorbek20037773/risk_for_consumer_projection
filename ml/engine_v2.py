"""Risk engine v2 — Uzbek signals only, strictly prior data, data-driven weights.

  python -m ml.engine_v2

Approved approach (user, 2026-12-02): the score is built from Uzbekistan's own signals; the
external labelled data only validates that price screens work (docs/benchmark.md).

Leakage rules
  * history features use only EARLIER lots (expanding windows, chronological loops);
  * calibration constants (expected price drop per competition level, its 10th percentile) are
    FROZEN on lots before CAL_END and applied unchanged afterwards;
  * IsolationForest is dropped (benchmark: ~chance level), no percentile rank of the score.

Signals (route A = supplier–supplier -> customer's commission; B = customer–supplier -> Committee only)
  lot rules (all lots):   low_comp_no_drop B, captive_customer B, repeat_pair B, winner_never_discounts B,
                          single_bidder B, drop_below_expected B
  refusal chains:          handoff_repeat A (lot handed refuser -> taker, same pair handed off before)
  protocol (prior-only):  perennial_runner_up A, cover_pair A, decorative_bidder A, fast_submissions A,
                          vat_anomaly A, commission_concentration B, subjective_decides B
Weights: w = clip(log2(lift), 0, 2.5) where lift = share among protocol 'suspicious' lots / share
among the RANDOM protocol sample (add-0.5 smoothing). Signals defined through the price drop are
halved (the suspicious group was selected by price drop). Signals with lift <= 1 get weight 0.
Score: raw = sum(w * flag); score = 100 * (1 - exp(-raw / 2)); qizil if score >= 70 (raw >= 2.41,
i.e. one very strong or several medium signals). Provisional until pilot labels exist.
Outputs: data/processed/lot_scores.parquet (v1 kept as lot_scores_v1.parquet), docs/model_v2.md
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
CAL_END = pd.Timestamp("2025-06-01")
RED = 70  # legacy display reference only; qizil now comes from the capacity queue (see main)
# Committee risk department capacity (user decision 2026-12-02): 8 lots per inspector per day; staff from the
# Nazorat settings (api/review.py DEFAULT_SETTINGS, 10). The daily queue = top lots by points, at most STAFF*PER_DAY.
STAFF, PER_DAY = 10, 8
# Alerts only for large lots (user decision 2026-12-03): start price >= 500 mln UZS. These are ~20% of lots but ~88% of
# the money, so the inspectors' fixed capacity goes where the stakes are. Scores are still computed for every lot.
MIN_ALERT_AMOUNT = 500_000_000
PRICE_DEFINED = {"low_comp_no_drop", "winner_never_discounts", "drop_below_expected", "cover_pair", "decorative_bidder"}
ROUTE = {"low_comp_no_drop": "B", "captive_customer": "B", "repeat_pair": "B", "winner_never_discounts": "B",
         "single_bidder": "B", "drop_below_expected": "B", "handoff_repeat": "A", "refusal_ring": "A", "perennial_runner_up": "A",
         "cover_pair": "A", "decorative_bidder": "A", "fast_submissions": "A", "vat_anomaly": "A",
         "commission_concentration": "B", "subjective_decides": "B", "inn_history": "A",
         "same_address": "A", "near_address": "A", "registered_same_period": "A", "new_firm_winner": "B",
         "customer_supplier_address": "B", "brand_in_spec": "B", "info_leak": "B"}

# Cabinet of Ministers resolution No. 653 (01.12.2026): which official risk indicator each signal matches.
# "2-ilova, №N" = annex of the regulation on anti-competitive actions (25 indicators); "17-d" = clause 17(d) signs.
VM653 = {
    "low_comp_no_drop": "VM-653, 2-ilova, №7", "single_bidder": "VM-653, 2-ilova, №7",
    "captive_customer": "VM-653, 2-ilova, №8", "repeat_pair": "VM-653, 2-ilova, №8",
    "commission_concentration": "VM-653, 2-ilova, №8", "registered_same_period": "VM-653, 2-ilova, №8",
    "new_firm_winner": "VM-653, 2-ilova, №8",
    "perennial_runner_up": "VM-653, 2-ilova, №9", "cover_pair": "VM-653, 2-ilova, №9",
    "decorative_bidder": "VM-653, 2-ilova, №9",
    "subjective_decides": "VM-653, 2-ilova, №5", "vat_anomaly": "VM-653, 2-ilova, №11",
    "same_address": "VM-653, 2-ilova, №21", "near_address": "VM-653, 2-ilova, №21",
    "fast_submissions": "VM-653, 2-ilova, №22 (bilvosita)", "customer_supplier_address": "VM-653, 2-ilova, №23",
    "handoff_repeat": "VM-653, 2-ilova, №25", "refusal_ring": "VM-653, 2-ilova, №25 va №9", "brand_in_spec": "VM-653, 2-ilova, №1",
    "info_leak": "VM-653, 2-nizom 6-band (ma'lumotni oshkor etish)",
    "winner_never_discounts": "VM-653, 2-nizom 17-d", "drop_below_expected": "VM-653, 2-nizom 17-d",
    "inn_history": "VM-653, 2-nizom 17-d",
}
TEXT = {
    "low_comp_no_drop": lambda r: f"Savdoda {int(r.n_participants)} ta ishtirokchi qatnashgan va narx atigi {r.price_drop:.1%} ga tushgan.",
    "captive_customer": lambda r: f"G'olib shu buyurtmachining oldingi {int(r.cust_prior_lots)} ta savdosining {r.winner_share_at_customer:.0%} ini yutgan.",
    "repeat_pair": lambda r: f"G'olib shu buyurtmachida bundan oldin {int(r.pair_prior_wins)} marta yutgan.",
    "winner_never_discounts": lambda r: f"G'olib oldingi {int(r.winner_prior_wins)} ta g'alabasining {r.winner_prior_lowdrop_rate:.0%} ida narxni deyarli tushirmagan.",
    "single_bidder": lambda r: "Savdoda yagona ishtirokchi qatnashgan.",
    "drop_below_expected": lambda r: f"Narx pasayishi ({r.price_drop:.1%}) shu raqobat darajasi uchun odatdagidan ({r.expected_drop_frozen:.1%}) ancha past.",
    "refusal_ring": lambda r: "G'olib firma oldingi rad etish zanjirlarida yopiq halqa (3–4 firma) yoki ikki tomonlama lot almashinuvi a'zosi.",
    "handoff_repeat": lambda r: "Lot g'olib rad etgach zaxira g'olibga o'tgan; shu ikki firma o'rtasida bunday o'tkazish oldin ham bo'lgan.",
    "perennial_runner_up": lambda r: "Ishtirokchilardan biri oldingi savdolarda kamida 2 marta zaxira g'olib bo'lgan va kutilganidan ancha kam yutgan (binomial test, p < 0,05).",
    "cover_pair": lambda r: "G'olib va 2-o'rindagi firma oldin ham birga qatnashgan; har safar o'sha firma yutgan, ikkinchisi 5% dan kam qimmat taklif bergan.",
    "decorative_bidder": lambda r: "Yutqazgan ishtirokchi oldingi savdolarda ham doim boshlang'ich narxga teng taklif bergan.",
    "fast_submissions": lambda r: "Ikki taklif 10 daqiqadan kam farq bilan yuborilgan.",
    "vat_anomaly": lambda r: "Takliflardan birida QQS summasi narxga nisbatan g'ayritabiiy kichik yozilgan.",
    "commission_concentration": lambda r: "Shu tarkibdagi komissiyaning oldingi savdolarining yarmidan ko'pini o'sha firma yutgan.",
    "subjective_decides": lambda r: "Ball usulida eng arzon taklif yutmagan (g'olibni texnik ball hal qilgan); bu buyurtmachida bunday holat oldin ham bo'lgan.",
    "inn_history": lambda r: f"G'olib yoki ishtirokchilar INN tarixida shu kungacha {int(r.inn_prior_events)} ta xavf hodisasi qayd etilgan "
                             "(zaxira g'olib bo'lib yutmaslik, g'olibga yaqin narx, boshlang'ich narxdagi taklif, malaka tekshiruvi).",
    "same_address": lambda r: "Ikki ishtirokchining yuridik manzili davlat reyestrida bir xil.",
    "near_address": lambda r: "Ikki ishtirokchi bitta ko'chada joylashgan (uy raqami farq qiladi).",
    "registered_same_period": lambda r: "Ikki ishtirokchi bir-biridan 30 kun ichida ro'yxatdan o'tgan.",
    "new_firm_winner": lambda r: "G'olib firma tenderdan 6 oydan kam vaqt oldin ro'yxatdan o'tgan.",
    "customer_supplier_address": lambda r: "Buyurtmachi va g'olibning yuridik manzili davlat reyestrida bir xil.",
    "brand_in_spec": lambda r: "Xarid predmetida aniq brend yoki model ko'rsatilgan, \"ekvivalent\" so'zi yo'q.",
    "info_leak": lambda r: "G'olib taklifni eng oxirida yuborgan va 2-o'rindan 0,5% dan kam arzon; bu buyurtmachida bunday holat oldin ham bo'lgan.",
}


# "What to check" — one concrete, lawful verification step per signal (shown to the inspector;
# route-A items are also shown to the customer's commission).
CHECK = {
    "low_comp_no_drop": "Nega faqat kam ishtirokchi qatnashganini tekshiring: e'lon muddati, talablar va chetlatilganlar.",
    "captive_customer": "Buyurtmachining shu yetkazib beruvchi bilan oxirgi shartnomalarini va komissiya tarkibini ko'rib chiqing.",
    "repeat_pair": "G'olib va buyurtmachi o'rtasidagi bog'liqlikni (ta'sischi, rahbar, manzil) tekshiring.",
    "winner_never_discounts": "G'olib narxlarini o'xshash tovar bo'yicha bozor narxi bilan solishtiring.",
    "single_bidder": "Texnik topshiriq raqobatni cheklamaganini (brend, tajriba talablari) tekshiring.",
    "drop_below_expected": "Narx pasayishini shu toifadagi o'xshash savdolar bilan solishtiring.",
    "refusal_ring": "Halqadagi firmalarning ta'sischilari, manzillari va o'zaro lot o'tkazishlar tarixini (Guruh sahifasi) tekshiring.",
    "handoff_repeat": "Ikki firma o'rtasidagi lot o'tkazishlar tarixini va zakalat saqlab qolinganini tekshiring.",
    "perennial_runner_up": "Doim 2-o'rinda turgan firma va g'olibning ta'sischilari va rahbarlarini solishtiring.",
    "cover_pair": "Ikki taklif hujjatlarining muallifi, shabloni va yuborilgan IP manzilini UZEX'dan so'rang.",
    "decorative_bidder": "Yutqazgan firma haqiqatan yutishga harakat qilganmi — uning boshqa savdolardagi takliflarini ko'ring.",
    "fast_submissions": "Takliflar yuborilgan IP manzil va ERI imzolovchisini UZEX'dan so'rang.",
    "vat_anomaly": "QQS hisob-kitobi qanday to'ldirilganini va taklif kim tomonidan tayyorlanganini so'rang.",
    "commission_concentration": "Komissiya a'zolari va g'olib o'rtasida manfaatlar to'qnashuvi yo'qligini tekshiring.",
    "subjective_decides": "Texnik ballar va ekspert izohlarining asosliligini tekshiring.",
    "inn_history": "Firmaning INN tarixidagi oldingi hodisalarni (kompaniya profili) ko'rib chiqing.",
    "same_address": "Bir manzildagi ishtirokchilarning ta'sischi va rahbarlarini davlat reyestridan solishtiring.",
    "near_address": "Bir ko'chadagi ishtirokchilar o'rtasida egalik yoki qarindoshlik bog'liqligini tekshiring.",
    "registered_same_period": "Bir vaqtda ochilgan firmalarning ta'sischilari bir xil emasligini tekshiring.",
    "new_firm_winner": "Yangi ochilgan g'olibning tajribasi va buyurtmachi bilan bog'liqligini tekshiring.",
    "customer_supplier_address": "Buyurtmachi va g'olib bir manzilda: ular o'rtasida bog'liqlik yoki manfaatlar to'qnashuvi yo'qligini tekshiring.",
    "brand_in_spec": "Hujjatda aniq brend/model ko'rsatilishi qonuniy istisnoga (mavjud uskunaga xizmat) kiradimi — tekshiring.",
    "info_leak": "Takliflar ochilgunga qadar raqib narxlariga kim kira olganini (tizim loglari, komissiya kotibi) tekshiring.",
}


def norm(s: pd.Series) -> pd.Series:
    return (s.fillna("").astype(str).str.upper().str.replace(r"[\"'`«»“”]", "", regex=True)
            .str.replace(r"\s+", " ", regex=True).str.strip())


# ------------------------------------------------------------------ lot rules (fix look-ahead)
def lot_rules(s: pd.DataFrame) -> pd.DataFrame:
    s = s.copy()
    s["protocol_date"] = pd.to_datetime(s.protocol_date)
    comp = s.n_participants.clip(upper=8)
    cal = s[s.protocol_date < CAL_END]
    exp_map = cal.groupby(cal.n_participants.clip(upper=8)).price_drop.median()
    s["expected_drop_frozen"] = comp.map(exp_map).fillna(cal.price_drop.median())
    dev = s.price_drop - s.expected_drop_frozen
    q10 = (cal.price_drop - comp.loc[cal.index].map(exp_map)).quantile(0.10)
    s["f_low_comp_no_drop"] = ((s.n_participants <= 2) & (s.price_drop < 0.01)).astype(int)
    # Captive customer with false-positive control: the customer must have had >= 3 distinct winners before (a real
    # market, not a sole natural supplier), and utilities/networks (gas, power, water, heat, telecom) are excluded.
    o = s.sort_values(["protocol_date", "deal_id"]).assign(_day=lambda x: x.protocol_date.dt.normalize())
    o["_fp"] = (o.groupby(["customer_stir", "winner_stir"]).cumcount() == 0).astype(int)
    # distinct winners on strictly earlier days
    prior_winners = o.groupby("customer_stir")._fp.cumsum() - o.groupby(["customer_stir", "_day"])._fp.cumsum()
    s["cust_prior_winners"] = prior_winners.reindex(s.index)
    utility = s.customer_name.fillna("").str.lower().str.contains(
        r"газ|gaz|электр|elektr|энерг|energ|сув|suv|водо|канал|kanaliz|иссиқ|issiq|тепл|телеком|telekom|aloqa|алоқа|uztelecom|hududgaz|худудгаз",
        regex=True)
    s["f_captive_customer"] = ((s.cust_prior_lots >= 10) & (s.winner_share_at_customer >= 0.5)
                               & (s.cust_prior_winners >= 3) & ~utility).astype(int)
    s["f_repeat_pair"] = (s.pair_prior_wins >= 5).astype(int)
    s["f_winner_never_discounts"] = ((s.winner_prior_wins >= 5) & (s.winner_prior_lowdrop_rate >= 0.8)).astype(int)
    s["f_single_bidder"] = (s.n_participants == 1).astype(int)
    s["f_drop_below_expected"] = (dev < q10).astype(int)
    return s, {"cal_end": str(CAL_END.date()), "expected_drop": {str(k): round(float(v), 4) for k, v in exp_map.items()},
               "drop_dev_q10": round(float(q10), 4)}


# ------------------------------------------------------------------ refusal chains (prior-only)
def refusal_flags(s: pd.DataFrame) -> pd.Series:
    rp = pd.read_parquet(P / "refusal_pairs.parquet").sort_values("taken_at")
    seen = defaultdict(int)
    flagged = set()
    for r in rp.itertuples():
        key = tuple(sorted((str(r.refuser), str(r.taker))))
        if seen[key] >= 1:
            flagged.add((r.trade_id, str(r.taker)))
        seen[key] += 1
    firm = s.winner_stir.fillna(s.winner_name).astype(str)
    return pd.Series([int((t, f) in flagged) for t, f in zip(s.trade_id, firm)], index=s.index)


def ring_flags(s: pd.DataFrame) -> pd.Series:
    """Refusal ring (user decision 2026-12-02): the lot's winner is, on strictly EARLIER days, part of a reciprocal
    refusal pair (A->B and B->A) or a closed refusal loop of 3-4 firms (refuser -> taker edges)."""
    import networkx as nx
    rp = pd.read_parquet(P / "refusal_pairs.parquet").dropna(subset=["refuser", "taker"]).sort_values("taken_at")
    rp_day = pd.to_datetime(rp.taken_at).dt.normalize().to_numpy()
    edges = list(zip(rp.refuser.astype(str), rp.taker.astype(str)))
    firm = s.winner_stir.fillna(s.winner_name).astype(str)
    day = s.protocol_date.dt.normalize()
    G, i, members, out = nx.DiGraph(), 0, set(), pd.Series(0, index=s.index)
    for d in sorted(day.unique()):
        added = False
        while i < len(edges) and rp_day[i] < d:
            if edges[i][0] != edges[i][1]:
                G.add_edge(*edges[i]); added = True
            i += 1
        if added:
            members = {u for u, v in G.edges if G.has_edge(v, u)}
            for c in nx.simple_cycles(G, length_bound=4):
                if len(c) >= 3:
                    members.update(c)
        idx = day.index[day == d]
        out.loc[idx] = firm.loc[idx].isin(members).astype(int).to_numpy()
    return out


# ------------------------------------------------------------------ protocol signals (prior-only)
def protocol_flags() -> pd.DataFrame:
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    lots = pd.read_parquet(P / "protocol_lots.parquet").set_index("trade_id")
    com = pd.read_parquet(P / "protocol_commission.parquet")
    from ml.inn_profile import norm as firm_key  # same firm key as the INN profile (legal forms stripped)
    import bisect
    bids["firm"] = firm_key(bids.bidder_name).to_numpy()
    voting = com[com.role.isin(["Komissiya raisi", "Komissiya a'zosi"])]
    comp = voting.groupby("trade_id").full_name.apply(lambda x: hashlib.sha256("|".join(sorted(norm(x))).encode()).hexdigest()[:10])
    # Wins are counted over ALL etender deals (not only the protocol sample), strictly before the lot's day.
    deals = pd.read_parquet(P / "etender_deals.parquet", columns=["winner_name", "protocol_date"])
    deals["firm"] = firm_key(deals.winner_name).to_numpy()
    deals["day"] = pd.to_datetime(deals.protocol_date).dt.normalize()
    win_days = {f: sorted(g.day) for f, g in deals.groupby("firm")}

    def prior_wins(firm, day):
        d = win_days.get(firm)
        return bisect.bisect_left(d, day) if d else 0

    from scipy.stats import binom
    cust_of = (pd.read_parquet(P / "etender_deals.parquet", columns=["trade_id", "customer_stir"])
               .drop_duplicates("trade_id").set_index("trade_id").customer_stir.astype(str).to_dict())
    lots["day"] = pd.to_datetime(lots.protocol_datetime).dt.normalize()
    reserve, loser_n, decor_n = defaultdict(int), defaultdict(int), defaultdict(int)
    part_n, win_n, p_sum = defaultdict(int), defaultdict(int), defaultdict(float)  # prior protocol participation
    leak_hist, subj_hist = defaultdict(int), defaultdict(int)  # per customer, prior events
    pair_hist: dict = defaultdict(list)
    comp_hist: dict = defaultdict(list)
    out = []
    pending: list = []  # state updates applied only when the day changes (no same-day "history")
    cur_day = None
    for tid in lots.sort_values("protocol_datetime").index:
        day = lots.at[tid, "day"]
        if day != cur_day:
            for upd in pending:
                upd()
            pending, cur_day = [], day
        g = bids[bids.trade_id == tid]
        q = g[g.qualified.fillna(False) & g.price_total.notna()].sort_values("price_total")
        st = lots.at[tid, "start_amount"]
        w = q[q.is_winner.fillna(False)]
        win = w.firm.iloc[0] if len(w) else None
        losers = q[~q.is_winner.fillna(False)]
        f = {"trade_id": tid}
        # Binomial test instead of "never won": a firm that bid k>=3 prior protocol lots (>=2 as reserve) and won w of
        # them, where its fair win chance per lot is 1/n_bidders, is flagged if P(X <= w) < 0.05 (a cartel may let the
        # "phantom" win 1 in 6). Wins over all deals must also be rare (<= w) so outside wins are not ignored.
        def perennial(x):
            k = part_n[x]
            if k < 3 or reserve[x] < 2:
                return False
            pbar = p_sum[x] / k
            return binom.cdf(win_n[x], k, pbar) < 0.05 and prior_wins(x, day) <= win_n[x] + 1
        f["perennial_runner_up"] = int(any(perennial(x) for x in g.firm))
        cover = 0
        if win is not None:
            wp = w.price_total.iloc[0]
            for lo in losers.itertuples():
                gap = lo.price_total / wp - 1 if wp else np.nan
                key = tuple(sorted((win, lo.firm)))
                hist = pair_hist[key]
                if hist and all(h[0] == win and h[1] <= 0.05 for h in hist) and gap <= 0.05:
                    cover = 1
        f["cover_pair"] = cover
        f["decorative_bidder"] = int(any(loser_n[lo.firm] >= 2 and decor_n[lo.firm] / loser_n[lo.firm] >= 0.8
                                         and st and lo.price_total / st >= 0.99 for lo in losers.itertuples()))
        t = g.submitted_at.dropna().sort_values()
        gap_min = t.diff().dt.total_seconds().div(60).min() if len(t) > 1 else np.nan
        f["fast_submissions"] = int(pd.notna(gap_min) and gap_min <= 10)
        vr = (q.vat / q.price_no_vat).replace([np.inf, -np.inf], np.nan)
        f["vat_anomaly"] = int(((vr > 0) & (vr < 0.01)).any())
        cus = cust_of.get(tid)
        not_cheapest = win is not None and w.price_total.iloc[0] > q.price_total.min() + 1e-6
        is_ball = str(lots.at[tid, "eval_method"]).startswith("Ball")
        # Strengthened (VM-653 No.5): in a points-based lot the winner was not the cheapest, and this already happened
        # at the same customer before (prior days only).
        f["subjective_decides"] = int(not_cheapest and is_ball and subj_hist[cus] >= 1)
        # Information-leak proxy (VM-653 2-nizom 6-band: disclosing bid information): the winner submitted LAST and
        # undercut the 2nd-best bid by < 0.5%, and this pattern already occurred at the same customer before.
        leak = False
        if win is not None and len(q) >= 2 and q.submitted_at.notna().all():
            last_firm = q.sort_values("submitted_at").firm.iloc[-1]
            second = q[~q.is_winner.fillna(False)].price_total.min()
            wp_ = w.price_total.iloc[0]
            leak = last_firm == win and pd.notna(second) and second > 0 and 0 <= (second - wp_) / second < 0.005
        f["info_leak"] = int(leak and leak_hist[cus] >= 1)
        c = comp.get(tid)
        ch = comp_hist[c] if c else []
        f["commission_concentration"] = int(win is not None and len(ch) >= 5 and ch.count(win) / len(ch) >= 0.5)
        out.append(f)

        # ---- state update, deferred to the next day
        nb = max(len(q), 1)

        def upd(g=g, losers=losers, w=w, win=win, st=st, c=c, cus=cus, leak=leak, subj=not_cheapest and is_ball, nb=nb, q=q):
            for x in g.firm:
                reserve[x] += int(g.loc[g.firm == x, "is_reserve"].fillna(False).any())
            for x in q.firm:
                part_n[x] += 1
                p_sum[x] += 1.0 / nb
                win_n[x] += int(x == win)
            leak_hist[cus] += int(leak)
            subj_hist[cus] += int(subj)
            for lo in losers.itertuples():
                loser_n[lo.firm] += 1
                decor_n[lo.firm] += int(bool(st) and lo.price_total / st >= 0.99)
                if win is not None and len(w):
                    pair_hist[tuple(sorted((win, lo.firm)))].append((win, lo.price_total / w.price_total.iloc[0] - 1))
            if c and win is not None:
                comp_hist[c].append(win)
        pending.append(upd)
    return pd.DataFrame(out)


PROTOCOL_SIGNALS = {"perennial_runner_up", "cover_pair", "decorative_bidder", "fast_submissions", "vat_anomaly",
                    "commission_concentration", "subjective_decides", "inn_history",
                    "same_address", "near_address", "registered_same_period", "new_firm_winner",
                    "customer_supplier_address", "brand_in_spec", "info_leak"}
BRAND_RE = (r"(?:марки|марка|модели|модель|бренд|brend|brand|производства|фирмы|model)\s*[:«\"'(]?\s*[a-z][a-z0-9\-]{1,}")
EQUIV_RE = r"эквивал|ekvival|аналог|analog|равноценн|yoki unga teng"


def registry_flags() -> pd.DataFrame:
    """Per protocol lot, from the public registry (legal address, registration date) of the bidders.
    Bidder names -> STIR via etender winner names and the protocol winner/reserve STIRs."""
    from ml.inn_profile import norm as firm_key
    reg_path = P / "registry.parquet"
    if not reg_path.exists():
        return pd.DataFrame(columns=["trade_id"])
    reg = pd.read_parquet(reg_path).drop_duplicates("stir").set_index("stir")
    reg["street_key"] = reg.address_key.str.replace(r"\b\d+[a-z]?\s*-?\s*(uy|уй|xonadon|kv)\b.*$", "", regex=True).str.strip()
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    lots = pd.read_parquet(P / "protocol_lots.parquet").set_index("trade_id")
    deals = pd.read_parquet(P / "etender_deals.parquet", columns=["winner_name", "winner_stir"])
    deals["firm"] = firm_key(deals.winner_name).to_numpy()
    name2stir = deals.dropna(subset=["winner_stir"]).drop_duplicates("firm").set_index("firm").winner_stir.to_dict()
    for col_n, col_s in (("winner_name", "winner_stir"), ("reserve_name", "reserve_stir")):
        for n, s_ in zip(firm_key(lots[col_n]), lots[col_s]):
            if isinstance(s_, str) and n:
                name2stir.setdefault(n, s_)
    bids["stir"] = firm_key(bids.bidder_name).map(name2stir)
    deals_c = pd.read_parquet(P / "etender_deals.parquet", columns=["trade_id", "customer_stir"]).drop_duplicates("trade_id")
    cust_of = deals_c.set_index("trade_id").customer_stir.astype(str).to_dict()
    brand_lots = set()
    pp = P / "protocol_products.parquet"
    if pp.exists():
        pr = pd.read_parquet(pp)
        txt = (pr.product_name.fillna("") + " " + pr.details.fillna("")).str.lower()
        brand_lots = set(pr[txt.str.contains(BRAND_RE, regex=True) & ~txt.str.contains(EQUIV_RE, regex=True)].trade_id)
    out = []
    for tid, g in bids.groupby("trade_id"):
        st = [s for s in g.stir.dropna().unique() if s in reg.index]
        r = reg.loc[st] if st else reg.iloc[:0]
        addr = r.address_key.dropna()
        street = r.street_key.dropna()
        dates = r.reg_date.dropna().sort_values()
        lot_day = pd.to_datetime(lots.at[tid, "protocol_datetime"]) if tid in lots.index else pd.NaT
        win_stir = g.loc[g.is_winner.fillna(False), "stir"].dropna()
        win_date = reg.reg_date.get(win_stir.iloc[0]) if len(win_stir) and win_stir.iloc[0] in reg.index else pd.NaT
        out.append({
            "trade_id": tid,
            "same_address": int(addr.duplicated().any()),
            "near_address": int(street[street.str.len() > 10].duplicated().any() and not addr.duplicated().any()),
            "registered_same_period": int(len(dates) >= 2 and dates.diff().dt.days.min() <= 30),
            "new_firm_winner": int(pd.notna(win_date) and pd.notna(lot_day) and 0 <= (lot_day - win_date).days < 180),
            "customer_supplier_address": int(bool(len(win_stir)) and win_stir.iloc[0] in reg.index and cust_of.get(tid) in reg.index
                                             and pd.notna(reg.address_key.get(win_stir.iloc[0]))
                                             and reg.address_key.get(win_stir.iloc[0]) == reg.address_key.get(cust_of.get(tid))),
            "brand_in_spec": int(tid in brand_lots),
        })
    return pd.DataFrame(out)
PRICE_DEFINED = PRICE_DEFINED | {"inn_history"}  # partly built from cover/decorative events -> halved
# These lot-level signals are (near-)definitional of the 'suspicious' selection rule (few bidders + price
# drop < 1%), so a lift would be circular: they get a fixed, clearly labelled expert weight instead.
DEFINITIONAL = {"low_comp_no_drop": 0.5, "winner_never_discounts": 0.5, "drop_below_expected": 0.5}


def _mh_or(df: pd.DataFrame, col: str, y: pd.Series, strata: pd.Series) -> tuple[float, int]:
    """Mantel-Haenszel odds ratio of outcome y vs signal col, pooled over strata (Haldane +0.5)."""
    num = den = 0.0
    for _, idx in df.groupby(strata).groups.items():
        x, t = df.loc[idx, col].astype(int), y.loc[idx].astype(int)
        n = len(idx)
        if n < 2:
            continue
        a = ((x == 1) & (t == 1)).sum() + 0.5
        b = ((x == 1) & (t == 0)).sum() + 0.5
        c = ((x == 0) & (t == 1)).sum() + 0.5
        d = ((x == 0) & (t == 0)).sum() + 0.5
        num += a * d / (n + 2)
        den += b * c / (n + 2)
    return (num / den if den else np.nan), int(df[col].sum())


PLACEBO_SIGNALS = {"perennial_runner_up", "commission_concentration", "cover_pair", "decorative_bidder"}
PRICE_CAP = {"cover_pair", "decorative_bidder"}  # price-defined: never above the expert weight 0.5


def _placebo_weight(f: str, pl: dict, n_eff: int) -> tuple[float, float, float, str]:
    """Pair/history signal weight from the placebo test (ml/placebo.py): bidders are shuffled across lots within
    strata, k=200 times; ratio = observed fires / placebo fires. The STRICTER of the two nulls is used
    (main strata vs same-customer strata). w = clip(log2 ratio, 0, 2.5) * m/(m+30), m = distinct customers
    among the fires (cluster-level evidence); 0 if the observed value is
    inside the placebo 95% band or p >= 0.05 (not distinguishable from chance)."""
    a, b = pl["signals"][f], pl["sensitivity_same_customer"]["signals"][f]
    n = a["observed_fires"]
    null = max(a["placebo_mean_fires"], b["placebo_mean_fires"])
    ratio = n / (null + 0.5)
    p = max(a["p_value"], b["p_value"])
    inside = a["inside_placebo_band"] or b["inside_placebo_band"]
    if inside or p >= 0.05:
        return 0.0, ratio, p, "placebo: tasodifdan farqsiz"
    # lots of one customer are not independent evidence: shrink by the number of DISTINCT customers
    w = float(np.clip(np.log2(ratio), 0, 2.5)) * n_eff / (n_eff + 30)
    if f in PRICE_CAP:
        w = min(w, 0.5)
    return w, ratio, p, "placebo testi (kuzatilgan ÷ tasodifiy)"


def weights(s: pd.DataFrame, flags: list[str]) -> pd.DataFrame:
    """Non-circular weights (red-team review, 2026-12-02).
    The old method compared the 'suspicious' protocol sample (selected by 2-3 bidders AND drop < 1%) with random lots,
    which mostly measured similarity to that selection rule. New method:
      * population = UNSELECTED lots only: random + pre-contract protocol samples (protocol signals), or all lots of
        the last 12 months (lot-level signals);
      * outcome y = 'uncompetitive result' (<= 3 bidders AND price drop < 1%);
      * association = Mantel-Haenszel odds ratio within strata of customer type x lot-size band;
        w = clip(log2(OR), 0, 2.5) * m/(m+30), m = distinct customers among fires; fewer than 10 fires -> 0;
      * pair/history signals (perennial, commission, cover, decorative): weight from the placebo test instead;
      * signals DEFINED through price/competition (part of y) cannot be validated this way: fixed expert weight 0.5,
        backed by the external labelled benchmark (price-dispersion screens);
      * refusal hand-off (VM-653 No.25) cannot reach a low-competition outcome by construction: expert weight 0.5."""
    tg = pd.read_csv(ROOT / "data/raw/etender/protocols/_targets.csv").set_index("trade_id").group
    size_band = pd.qcut(s.log_start.rank(method="first"), 3, labels=False)
    s = s.assign(_y=((s.n_participants <= 3) & (s.price_drop < 0.01)).astype(int),
                 _strata=s.is_budget.astype(str) + "_" + size_band.astype(str))
    prot = s[s.has_protocol].drop_duplicates("trade_id")
    prot = prot[prot.trade_id.map(tg).isin(["random", "precontract"])]
    # lot-level signals: weights FROZEN on the 12 months before CAL_END (same as the price calibration), so every lot
    # after CAL_END is scored with weights learned only from earlier data (audit: last-12-month OR was unstable)
    last12 = s[(s.protocol_date < CAL_END) & (s.protocol_date >= CAL_END - pd.Timedelta(days=365))]
    expert = {"low_comp_no_drop", "winner_never_discounts", "drop_below_expected", "single_bidder", "handoff_repeat",
              "refusal_ring"}
    pl = json.loads((P / "placebo_results.json").read_text(encoding="utf-8"))
    rows = []
    for f in flags:
        col = f"f_{f}"
        if f in PLACEBO_SIGNALS:
            m = int(s.loc[s[col] == 1, "customer_stir"].nunique())
            w, ratio, p, why = _placebo_weight(f, pl, m)
            rows.append({"signal": f, "route": ROUTE[f], "source": f"{why}, x{ratio:.1f}, p={p:.3f}",
                         "n_fires": int(s[col].sum()), "n_cust": m, "or_mh": np.nan, "weight": round(w, 3)})
            continue
        if f in expert:
            why = ("ekspert (VM-653 №25; y o'lchay olmaydi)" if f in ("handoff_repeat", "refusal_ring")
                   else "tashqi benchmark (narx skrininglari)")
            rows.append({"signal": f, "route": ROUTE[f], "source": why, "n_fires": int(s[col].sum()),
                         "n_cust": int(s.loc[s[col] == 1, "customer_stir"].nunique()), "or_mh": np.nan,
                         "weight": 0.5})
            continue
        pop = prot if f in PROTOCOL_SIGNALS else last12
        strata = pop._strata
        if f == "captive_customer":  # nested in repeat_pair and overlaps winner_never_discounts: count only what it ADDS
            strata = strata + "_" + pop.f_repeat_pair.astype(str) + pop.f_winner_never_discounts.astype(str)
        orr, n = _mh_or(pop, col, pop._y, strata)
        # shrinkage by independent evidence: m = distinct customers among the fires (one customer's 90 lots are one
        # case, not 90); few fires/customers -> weight pulled towards 0
        m = int(pop.loc[pop[col] == 1, "customer_stir"].nunique())
        w = float(np.clip(np.log2(orr), 0, 2.5)) * m / (m + 30) if n >= 10 and pd.notna(orr) and orr > 1 else 0.0
        rows.append({"signal": f, "route": ROUTE[f],
                     "source": ("tanlanmagan bayonnomalar (MH)" if f in PROTOCOL_SIGNALS else "lotlar, 12 oy CAL_END gacha (MH)")
                     + ("" if n >= 10 else ", kam"),
                     "n_fires": n, "n_cust": m, "or_mh": orr, "weight": round(w, 3)})
    return pd.DataFrame(rows)


def main() -> None:
    v1 = pd.read_parquet(P / "lot_scores.parquet")
    if "model_version" not in v1 or (v1.get("model_version") != "v2").all():
        v1.to_parquet(P / "lot_scores_v1.parquet", index=False)
    else:
        v1 = pd.read_parquet(P / "lot_scores_v1.parquet")
    s, calib = lot_rules(v1)
    s["f_handoff_repeat"] = refusal_flags(s)
    s["f_refusal_ring"] = ring_flags(s)
    pf = protocol_flags()
    prot_cols = [c for c in pf.columns if c != "trade_id"]
    s = s.merge(pf.rename(columns={c: f"f_{c}" for c in prot_cols}), on="trade_id", how="left")
    for c in prot_cols:
        s[f"f_{c}"] = s[f"f_{c}"].fillna(0).astype(int)
    s["has_protocol"] = s.trade_id.isin(pf.trade_id)
    rf = registry_flags()
    reg_cols = ["same_address", "near_address", "registered_same_period", "new_firm_winner",
                "customer_supplier_address", "brand_in_spec"]
    s = s.merge(rf.rename(columns={c: f"f_{c}" for c in reg_cols if c in rf.columns}), on="trade_id", how="left")
    for c in reg_cols:
        s[f"f_{c}"] = s.get(f"f_{c}", 0)
        s[f"f_{c}"] = s[f"f_{c}"].fillna(0).astype(int)

    # INN history: distinct prior risk events of the winner (all lots) + bidders (protocol lots)
    from ml.inn_profile import build_events, norm, prior_event_counts
    # Only protocol-based events count for the score: on the protocol sample they show lift 2.3 at >= 3
    # events, while hand-off (refusal) history is LESS common among suspicious lots (lift ~0.6), so it
    # is kept in the INN profile for display but not scored.
    events = build_events()
    events = events[~events.event.str.startswith("handoff")].assign(date=lambda e: e.date.dt.normalize())
    bids = pd.read_parquet(P / "protocol_bids.parquet")
    bidder_sets = bids.assign(firm=norm(bids.bidder_name).to_numpy()).groupby("trade_id").firm.apply(set)
    win = norm(s.winner_name).to_numpy()
    firms = [({w} | bidder_sets.get(t, set())) - {""} for w, t in zip(win, s.trade_id)]
    s["inn_prior_events"] = prior_event_counts(
        pd.DataFrame({"date": s.protocol_date.dt.normalize().to_numpy(), "trade_id": s.trade_id.to_numpy(), "firms": firms}),
        events).to_numpy()  # strictly earlier DAYS only
    s["f_inn_history"] = (s.inn_prior_events >= 3).astype(int)

    flags = list(ROUTE)
    W = weights(s, flags)
    wmap = dict(zip(W.signal, W.weight))

    # 100-point system (user decision 2026-12-02): every risk indicator has a fixed number of points,
    # points_i = 100 * w_i / sum(w): 100 = every validated indicator fired. Points come from the data-driven weights,
    # none is set by hand. Indicators whose weight is 0 (too few cases to validate) are still shown as reasons
    # with 0 points ("kuzatuvda").
    total_w = float(W.weight.sum())
    pts = {f: int(round(100 * wmap[f] / total_w)) if total_w else 0 for f in flags}
    W["points"] = W.signal.map(pts)

    def score(cols):
        raw = sum(s[f"f_{f}"] * wmap[f] for f in cols)
        return raw, sum(s[f"f_{f}"] * pts[f] for f in cols).clip(upper=100).astype(int)

    s["rule_raw"], s["risk_score"] = score(flags)
    _, s["score_supplier"] = score([f for f in flags if ROUTE[f] == "A"])
    _, s["score_customer"] = score([f for f in flags if ROUTE[f] == "B"])
    # qizil = the lot enters the Committee's daily capacity queue: per protocol day, lots with >= 1 scored indicator,
    # ranked by points (ties: contract amount), at most STAFF*PER_DAY. No fixed score threshold.
    cap = STAFF * PER_DAY
    day = s.protocol_date.dt.normalize()
    s["alert_eligible"] = (s.start_amount >= MIN_ALERT_AMOUNT).astype(int)
    elig = s[s.alert_eligible == 1]
    rank = (elig.assign(_d=day[elig.index], _a=elig.start_amount.fillna(0))
            .sort_values(["_d", "risk_score", "_a"], ascending=[True, False, False])
            .groupby("_d").cumcount() + 1).reindex(s.index)
    s["queue_rank"] = rank
    # user decision 2026-12-02: qizil needs >= 2 indicators that carry points (one screen alone is never enough)
    s["n_indicators"] = sum((s[f"f_{f}"] > 0) & (pts[f] > 0) for f in flags).astype(int)
    s["risk_level"] = np.where((s.n_indicators >= 2) & (s.alert_eligible == 1) & (rank <= cap), "qizil", "yashil")

    texts, sig_json = [], []
    for r in s.itertuples():
        act = sorted([(pts[f], wmap[f], f) for f in flags if getattr(r, f"f_{f}")], reverse=True)
        sig_json.append(json.dumps([{"key": f, "route": ROUTE[f], "weight": w, "points": p, "text": TEXT[f](r),
                                     "check": CHECK[f], "vm653": VM653.get(f), "observed_only": p == 0}
                                    for p, w, f in act], ensure_ascii=False))
        texts.append(" | ".join(f"+{p} — {TEXT[f](r)}" if p else f"(kuzatuvda) {TEXT[f](r)}" for p, _, f in act[:3]))
    s["reasons"], s["signals_json"] = texts, sig_json
    # keep v1 rule-flag columns in sync for the UI (r_* names)
    for f in ("low_comp_no_drop", "captive_customer", "repeat_pair", "winner_never_discounts", "single_bidder", "drop_below_expected"):
        s[f"r_{f}"] = s[f"f_{f}"]
    s["anomaly_gated"] = 0.0
    s["model_version"] = "v2"
    s.to_parquet(P / "lot_scores.parquet", index=False)

    red = s.risk_level == "qizil"
    md = ["# Model v2 — O'zbekiston signallari", "", "Avtomatik: `python -m ml.engine_v2`. Qoidalar: faqat oldingi ma'lumot; kalibrlash "
          f"{calib['cal_end']} gacha muzlatilgan; IsolationForest olib tashlangan (benchmark: tasodifiy darajada).", "",
          "## Og'irliklar (ma'lumotdan, doiraviylik tuzatilgan)", "",
          "Faqat TANLANMAGAN lotlar (tasodifiy + shartnomagacha bayonnomalar; lot signallari uchun 12 oylik barcha lotlar). "
          "Natija: 'raqobatsiz natija' (≤3 ishtirokchi va narx < 1% tushgan). Bog'liqlik: buyurtmachi turi × lot hajmi qatlamlari "
          "ichida Mantel–Haenszel odds ratio; w = clip(log2 OR, 0, 2,5) × m/(m+30), m — signal yongan MUSTAQIL buyurtmachilar soni "
          "(bitta buyurtmachining 90 loti — bitta holat, 90 ta dalil emas; < 10 yonish — 0). Juftlik/tarix signallari (doimiy 2-o'rin, "
          "komissiya konsentratsiyasi, soxta juftlik, bezak taklif) og'irligi placebo testidan: kuzatilgan ÷ tasodifiy (qattiqroq nol "
          "gipoteza), xuddi shu m/(m+30) bilan; tasodifdan farqsiz bo'lsa — 0; narx orqali aniqlanganlari 0,5 dan oshmaydi. "
          "Narx/raqobat orqali aniqlangan lot signallari va rad etish zanjiri — 0,5 lik ekspert og'irligi (tashqi benchmark).", "",
          "| Signal | Yo'nalish | Manba | Yonish soni | Buyurtmachilar | MH odds ratio | Og'irlik | Ball (100 dan) |", "|---|---|---|---|---|---|---|---|"]
    for r in W.sort_values("weight", ascending=False).itertuples():
        orr = "—" if pd.isna(r.or_mh) else f"{r.or_mh:.2f}"
        md.append(f"| {r.signal} | {r.route} | {r.source} | {r.n_fires:,} | {r.n_cust:,} | {orr} | {r.weight:.2f} | {r.points} |")
    per_day = s.groupby(day).size()
    sig_day = s[s.risk_score > 0].groupby(day[s.risk_score > 0]).size().reindex(per_day.index, fill_value=0)
    md += ["", "## 100 ballik tizim", "",
           "Har bir indikator balli = 100 × og'irlik / barcha og'irliklar yig'indisi (100 = barcha tasdiqlangan indikatorlar yongan). "
           "Lot balli = yongan indikatorlar ballari yig'indisi. Og'irligi 0 bo'lgan indikatorlar sabab sifatida '(kuzatuvda)' "
           "belgisi bilan ko'rsatiladi, ball bermaydi.", "",
           "## Natija (sig'imga bog'langan navbat)", "",
           f"- Sig'im: {STAFF} inspektor × {PER_DAY} lot = kuniga {cap} lot (foydalanuvchi qarori, 2026-12-02). "
           f"Qizil = boshlang'ich narx ≥ {MIN_ALERT_AMOUNT / 1e6:,.0f} mln so'm VA kamida 2 ta ball beruvchi indikator yongan VA shu kungi navbatga (ball bo'yicha tartib) sig'gan lot. "
           "Qat'iy ball chegarasi yo'q.",
           f"- Kuniga lotlar: mediana {per_day.median():.0f}; ulardan indikatorli: mediana {sig_day.median():.0f}, "
           f"90-persentil {sig_day.quantile(0.9):.0f}. Sig'imdan oshgan kunlar: {(sig_day > cap).sum()} / {len(per_day)}.",
           f"- Baholangan lotlar: {len(s):,}; qizil: {red.sum():,} ({red.mean():.1%}).",
           f"- Bayonnomasi bor lotlar: {s.has_protocol.sum():,}; ulardan qizil: {(red & s.has_protocol).sum():,}.",
           f"- Ball taqsimoti: " + ", ".join(f"≥{t}: {(s.risk_score >= t).sum():,}" for t in (10, 20, 30, 40, 50)) + ".",
           "", "## Kalibrlash (muzlatilgan)", "", "```", json.dumps(calib, ensure_ascii=False, indent=1), "```"]
    (ROOT / "docs" / "model_v2.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
