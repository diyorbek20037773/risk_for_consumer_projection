"""User-facing Uzbek (Latin) strings used by the API and the PDF report."""

PRODUCT = "Risk"

DISCLAIMER = (
    "Ushbu natija avtomatik skrining asosida olingan xavf signali bo'lib, qonunbuzarlik faktini "
    "tasdiqlamaydi. Yakuniy xulosa vakolatli organ tomonidan tekshiruv natijasida chiqariladi."
)
CLOSING = "Xulosa: tekshiruvga tavsiya etiladi. Bu ayblov emas, balki xavf signali."
SOURCES = "Manba: etender.uzex.uz, xarid.icppa.uz"
SOURCES_LIST = ["etender.uzex.uz", "xarid.icppa.uz"]
NO_PROTOCOL = "Bayonnoma ma'lumoti hali yuklanmagan"

LEVEL_LABEL = {
    "qizil": "Qizil — tekshiruvga tavsiya etiladi",
    "yashil": "Yashil — sezilarli xavf signali yo'q",
}

RULES = {
    "low_comp_no_drop": {
        "label": "Kam raqobat va narx deyarli tushmagan",
        "description": "Ishtirokchilar 2 tadan ko'p emas va narx pasayishi 1% dan kam.",
    },
    "captive_customer": {
        "label": "Buyurtmachida doimiy g'olib",
        "description": "G'olib shu buyurtmachining oldingi savdolarining kamida yarmini yutgan (kamida 10 ta savdo).",
    },
    "winner_never_discounts": {
        "label": "G'olib narxni tushirmaydi",
        "description": "G'olib oldingi g'alabalarining kamida 80% ida narxni deyarli tushirmagan.",
    },
    "single_bidder": {
        "label": "Yagona ishtirokchi",
        "description": "Savdoda faqat bitta ishtirokchi qatnashgan.",
    },
    "repeat_pair": {
        "label": "Takroriy juftlik",
        "description": "G'olib shu buyurtmachida bundan oldin kamida 5 marta yutgan.",
    },
    "drop_below_expected": {
        "label": "Narx pasayishi kutilganidan past",
        "description": "Narx pasayishi shu raqobat darajasi uchun odatdagidan ancha past (eng past 10%).",
    },
}

FEATURE_UZ = {
    "price_drop": "narx pasayishi",
    "drop_vs_expected": "kutilgan narx pasayishidan farq",
    "n_participants": "ishtirokchilar soni",
    "log_start": "lot summasi",
    "is_budget": "buyurtmachi turi",
    "log_cust_prior_lots": "buyurtmachining savdolar soni",
    "cust_prior_single_rate": "buyurtmachida yagona ishtirokchili savdolar ulushi",
    "cust_prior_lowcomp_rate": "buyurtmachida kam raqobatli savdolar ulushi",
    "cust_prior_lowdrop_rate": "buyurtmachida narx tushmagan savdolar ulushi",
    "winner_share_at_customer": "g'olibning shu buyurtmachidagi ulushi",
    "log_pair_prior_wins": "g'olib–buyurtmachi takroriy g'alabalari",
    "log_winner_prior_wins": "g'olibning g'alabalari soni",
    "winner_prior_lowdrop_rate": "g'olib narxni tushirmagan g'alabalar ulushi",
    "log_winner_prior_customers": "g'olibning buyurtmachilari soni",
}

# ---------------------------------------------------------------- Nazorat (Committee work queue)
PRE_CONTRACT_STATUS = "Баённома шакллантирилган"  # etender deal_status: protocol formed, contract not signed

REVIEW_STATUSES = {
    "yangi": "Yangi",
    "korib_chiqilmoqda": "Ko'rib chiqilmoqda",
    "asossiz": "Asossiz",
    "ogohlantirish": "Buyurtmachiga ogohlantirish",
    "toxtatish": "Shartnomani to'xtatib turish tavsiyasi",
}
REVIEW_OPEN = {"yangi", "korib_chiqilmoqda"}
REVIEW_STOP = {"ogohlantirish", "toxtatish"}

# Routing of a signal (non-negotiable; see api/nazorat.py docstring).
# - supplier_supplier: bid-level signals from protocols only (perennial runner-up, always-loser/filler, losing bid
#   at >= 99% of start, submissions <= 10 min apart, identical tech scores, cover pair). May be shown to the
#   customer's commission.
# - customer_supplier: every lot-level rule and the overall risk score. Committee ONLY, never in a customer view.
#   low_comp_no_drop and winner_never_discounts live here too: they fit customer-tailored specs equally well.
# TODO(ml): replace the rule-flag mapping with explicit signal types (affiliation, shared person,
# commission–supplier links) once those features exist.
ROUTING = {
    "supplier_supplier": {
        "flags": ["perennial_runner_up", "filler_bidder", "loser_at_start", "fast_submissions", "cover_pair", "same_tech"],
    },
    "customer_supplier": {
        "rules": ["captive_customer", "repeat_pair", "low_comp_no_drop", "winner_never_discounts"],
        "features": {"winner_share_at_customer": 0.5},  # winner holds >= 50% of the customer's prior lots
    },
}
