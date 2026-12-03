"""Project status / MVP snapshot for the "Loyiha holati" page (interim review, 2026-12-03).

  python scripts/make_status.py      -> data/processed/status.json and data/demo/status.json

Collects, from files already in the repo, what the page shows: data sources, EDA, the indicator (feature) table,
train/test/validation splits, benchmark metrics, PU, placebo, threshold history, real-case validation, the SYNTHETIC
integration scenario, remaining tasks and the team. Aggregates only: no firm or person names.
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
STATUS = {}


def dump(name, rows):
    STATUS[name] = rows
    print(name, len(rows))


T = json.loads((P / "totals.json").read_text(encoding="utf-8"))
E = json.loads((P / "eda_summary.json").read_text(encoding="utf-8"))
s = pd.read_parquet(P / "lot_scores.parquet")
v = E["volumes"]

# 1. KPI (one row)
dump("kpi", [{
    "lots_total": T["lots_total"], "red_total": T["red_total"], "red_share": round(T["red_share"] * 100, 1),
    "pre_contract_total": T["pre_contract_total"], "pre_contract_red": T["pre_contract_red"],
    "protocols_total": T["protocols_total"], "protocol_bids": v["protocol_bids"], "icppa_lots": v["icppa_lots"],
    "registry_firms": 1649, "max_score": int(s.risk_score.max()), "indicators_scored": 12, "indicators_total": 23,
    "capacity_per_day": 80, "date_from": T["date_from"], "date_to": T["date_to"]}])

# 2. data sources
dump("sources", [
    {"manba": "etender.uzex.uz — tugagan bitimlar", "nima": "buyurtmachi va g'olib STIR, boshlang'ich/shartnoma summasi, ishtirokchilar soni, holat",
     "qatorlar": v["etender_deals"], "davr": f"{v['etender_from']} — {v['etender_to']}", "turi": "real, ochiq API", "holat": "yig'ilgan"},
    {"manba": "etender bayonnoma PDF'lari", "nima": "har bir taklif narxi, texnik/yakuniy ball, yuborilgan vaqt, malaka, komissiya ovozlari",
     "qatorlar": v["protocols"], "davr": "2025-12 — 2026-12 (asosan)", "turi": "real, ochiq PDF", "holat": "1 065/1 065 parse qilingan"},
    {"manba": "bayonnomadagi takliflar", "nima": "ishtirokchi, narx, QQS, ballar, vaqt", "qatorlar": v["protocol_bids"],
     "davr": "bayonnomalar bilan", "turi": "real", "holat": "yig'ilgan"},
    {"manba": "xarid.icppa.uz — davlat xaridlari portali", "nima": "lot turi, ENKT kodi, viloyat, tuman", "qatorlar": v["icppa_lots"],
     "davr": f"{v['icppa_from']} — {v['icppa_to']}", "turi": "real, ochiq API", "holat": "yig'ilgan"},
    {"manba": "orginfo.uz — ochiq reyestr", "nima": "yuridik shaxs manzili va ro'yxatdan o'tgan sanasi", "qatorlar": 1649,
     "davr": "joriy", "turi": "real, ochiq sahifa", "holat": "faqat manzil+sana; ta'sischi/rahbar yo'q"},
    {"manba": "Mendeley — Imhof & Wallimann", "nima": "sud tasdiqlagan kartel takliflari (Yaponiya, Shveytsariya, Italiya)", "qatorlar": 23793,
     "davr": "tarixiy", "turi": "real label (chet el)", "holat": "benchmark uchun"},
    {"manba": "Mendeley — GTI (Fazekas va boshq.)", "nima": "7 Yevropa davlati, 73 kartel ishi, lot darajasi", "qatorlar": 15616,
     "davr": "tarixiy", "turi": "real label (chet el)", "holat": "benchmark uchun"},
    {"manba": "Qo'mita / matbuot ishlari", "nima": "tasdiqlangan 5 ta O'zbekiston loti", "qatorlar": 5, "davr": "2025—2026",
     "turi": "real label (UZ)", "holat": "validatsiya"},
    {"manba": "Telegram tergov kanallari (revizor)", "nima": "fosh qilingan lotlar: ta'sischi, manzil, telefon, email bog'lanishi", "qatorlar": 115,
     "davr": "2024-11 — 2026-11", "turi": "real label (UZ, jurnalistik)", "holat": "validatsiya; bayonnomalar do'st sessiyada yig'ilmoqda"},
    {"manba": "Sintetik integratsiya qatlami", "nima": "ta'sischi, FHDY, IP/ERI, e-faktura, bojxona — taxalluslar bilan", "qatorlar": 5207,
     "davr": "ssenariy", "turi": "SINTETIK", "holat": "faqat /ssenariy sahifasida"},
])

# 3. EDA: competition curve
g = s.assign(n=s.n_participants.clip(upper=8)).groupby("n")
comp = [{"ishtirokchilar": ("8+" if int(n) == 8 else str(int(n))), "lotlar": int(len(x)), "ulush": round(len(x) / len(s) * 100, 1),
         "narx_pasayishi_mediana": round(float(x.price_drop.median()) * 100, 1)} for n, x in g]
dump("competition", comp)

# 4. indicators (features) from model_v2.md
rows = []
for line in (ROOT / "docs" / "model_v2.md").read_text(encoding="utf-8").splitlines():
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) == 8 and c[0] != "Signal" and not c[0].startswith("---"):
        key, route, src, fires, cust, orr, w, pts = c
        method = ("placebo testi" if "placebo" in src else "Mantel–Haenszel (tanlanmagan lotlar)" if "MH" in src
                  else "ekspert / tashqi benchmark")
        rows.append({"indikator": key, "yonalish": "A (ishtirokchi↔ishtirokchi)" if route == "A" else "B (buyurtmachi↔ishtirokchi)",
                     "og_irlik_usuli": method, "yonishlar": int(fires.replace(",", "")), "buyurtmachilar": int(cust.replace(",", "")),
                     "og_irlik": float(w), "ball": int(pts), "holat": "ball beradi" if int(pts) > 0 else "kuzatuvda"})
dump("indicators", rows)

# 5. splits
dump("splits", [
    {"bosqich": "Benchmark — Imhof (taklif darajasi)", "label_y": "sud tasdiqlagan kartel (cartelperiod)", "qatorlar": 23793,
     "bolinish": "StratifiedGroupKFold 5 (koalitsiya bo'yicha) + leave-one-country-out (3 davlat)", "maqsad": "screen'lar real kartelni topadimi"},
    {"bosqich": "Benchmark — GTI (lot darajasi)", "label_y": "is_cartel (73 ish)", "qatorlar": 15616,
     "bolinish": "StratifiedGroupKFold 5 + leave-one-country-out (7 davlat)", "maqsad": "lot belgilari kartelni topadimi"},
    {"bosqich": "PU learning (UZ bayonnomalar)", "label_y": "P = oldingi kelishuv belgisi bor lotlar (206), U = qolgan 835", "qatorlar": 1041,
     "bolinish": "StratifiedGroupKFold (buyurtmachi bo'yicha), out-of-fold", "maqsad": "kimni birinchi tekshirish (tartib)"},
    {"bosqich": "Model v2 og'irliklari (lot signallari)", "label_y": "y yo'q; 'raqobatsiz natija' bilan MH bog'liqlik", "qatorlar": 0,
     "bolinish": "og'irlik 2024-06 — 2025-06 da o'rganiladi (CAL_END gacha), keyingi lotlarga qo'llanadi", "maqsad": "kelajak ma'lumotisiz og'irlik"},
    {"bosqich": "Placebo testi", "label_y": "y yo'q; firmalar lotlar orasida 200 marta aralashtiriladi", "qatorlar": 1065,
     "bolinish": "qatlamlar: buyurtmachi turi × takliflar soni × oy", "maqsad": "signal tasodifdan farq qiladimi"},
    {"bosqich": "Real validatsiya — Qo'mita/matbuot", "label_y": "tasdiqlangan ish", "qatorlar": 5,
     "bolinish": "faqat test (o'qitishda ishlatilmagan)", "maqsad": "real aniqlik"},
    {"bosqich": "Real validatsiya — Telegram tergovlari", "label_y": "fosh qilingan lot", "qatorlar": 115,
     "bolinish": "faqat test; keyin case-control (115 + ~150 nazorat)", "maqsad": "real aniqlik"},
    {"bosqich": "Sintetik integratsiya ssenariysi", "label_y": "sun'iy joylangan guruhlar (3,0% + 0,3%)", "qatorlar": T["lots_total"],
     "bolinish": "StratifiedGroupKFold 5 (buyurtmachi bo'yicha), 3 seed", "maqsad": "integratsiya bo'lsa nima bo'ladi"},
])

# 6. models (benchmark) from benchmark.md
models, title = [], None
for line in (ROOT / "docs" / "benchmark.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("**") and line.endswith("**") and "—" in line:
        title = line.strip("*")
        continue
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if title and len(c) == 8 and c[0] not in ("Model",) and not c[0].startswith("---"):
        try:
            vals = [float(x) for x in c[1:]]
        except ValueError:
            continue
        ds, rest = title.split(" — ", 1)
        models.append({"toplam": ds, "sinov": "boshqa davlat (LOCO)" if "boshqa davlat" in rest else "guruhlangan 5-fold CV",
                       "model": c[0], "pr_auc": vals[0], "roc_auc": vals[1], "precision": vals[2], "recall": vals[3],
                       "f1": vals[4], "fpr": vals[5], "precision_at_10": vals[6]})
dump("models", models)

# 7. PU
dump("pu", [{"model": "CatBoost (tanlandi)", "pr_auc": 0.342, "roc_auc": 0.629, "tasodifiy": 0.198},
            {"model": "LogisticRegression", "pr_auc": 0.253, "roc_auc": 0.604, "tasodifiy": 0.198}])

# 8. placebo
pl = json.loads((P / "placebo_results.json").read_text(encoding="utf-8"))
cust = {"perennial_runner_up": 1, "cover_pair": 41, "decorative_bidder": 20, "commission_concentration": 3}
dump("placebo", [{"signal": k, "kuzatilgan": pl["signals"][k]["observed_fires"],
                  "placebo_ortacha": round(pl["signals"][k]["placebo_mean_fires"], 1), "p": round(pl["signals"][k]["p_value"], 3),
                  "buyurtmachilar": cust[k],
                  "xulosa": ("tasodifdan farqsiz → 0 ball" if pl["signals"][k]["inside_placebo_band"]
                             else "bitta buyurtmachi klasteri → kichik ball" if cust[k] <= 3 else "tasdiqlandi")}
                 for k in cust])

# 9. threshold history
dump("thresholds", [
    {"qadam": "1. Boshlang'ich v2 (lift og'irliklar, ball ≥ 70)", "qizil": 58, "shartnomagacha": 44, "muammo": "og'irliklar tanlash qoidasiga o'xshashlikni o'lchagan (doiraviy)"},
    {"qadam": "2. Mantel–Haenszel + placebo (ball ≥ 70)", "qizil": 375, "shartnomagacha": 2, "muammo": "370 lot aynan 69,56 → yaxlitlash bilan qizil; bitta buyurtmachi klasteri"},
    {"qadam": "3. Kelajak ma'lumoti, ikki marta sanash, yaxlitlash tuzatildi (≥ 70)", "qizil": 0, "shartnomagacha": 0, "muammo": "to'g'ri hisobda hech bir lot 70 ga yetmaydi (max 63)"},
    {"qadam": "4. Sig'im 80/kun, ≥ 1 indikator", "qizil": 30011, "shartnomagacha": 514, "muammo": "sig'im kunlik hajmdan katta → 34% qizil"},
    {"qadam": "5. ≥ 2 ball beruvchi indikator + sig'im 80/kun + halqa", "qizil": 4214, "shartnomagacha": 141, "muammo": "foydalanuvchi qarori (2026-12-02); kichik lotlar ham navbatni egallaydi"},
    {"qadam": "6. JORIY: boshlang'ich narx ≥ 500 mln so'm + ≥ 2 indikator + sig'im 80/kun", "qizil": T["red_total"], "shartnomagacha": T["pre_contract_red"], "muammo": "foydalanuvchi qarori (2026-12-03): 500 mln+ lotlar — 20% lot, 88% pul"},
])

# 10. validation
dump("validation", [
    {"toplam": "Qo'mita/matbuot tasdiqlagan ishlar", "lotlar": 5, "qizil": 0, "ball_0_dan_katta": 3, "tasodifan_kutilgan_qizil": 0.03,
     "xulosa": "hammasi affillanganlik; ochiq savdo ma'lumotida ko'rinmaydi"},
    {"toplam": "Telegram tergovlari — hammasi", "lotlar": 115, "qizil": 2, "ball_0_dan_katta": 43, "tasodifan_kutilgan_qizil": 0.75,
     "xulosa": "57 tasi 500 mln+ (umumiy 20% ga nisbatan 50%) — 500 mln qoidasi to'g'ri yo'nalishda; lekin affillanganlik ko'rinmaydi"},
    {"toplam": "… ta'sischi/rahbar bog'lanishi", "lotlar": 66, "qizil": 0, "ball_0_dan_katta": 25, "tasodifan_kutilgan_qizil": 0.43, "xulosa": "reyestr grafi kerak"},
    {"toplam": "… bir manzil", "lotlar": 38, "qizil": 1, "ball_0_dan_katta": 16, "tasodifan_kutilgan_qizil": 0.25, "xulosa": "reyestr grafi kerak"},
    {"toplam": "… bir telefon", "lotlar": 11, "qizil": 0, "ball_0_dan_katta": 4, "tasodifan_kutilgan_qizil": 0.07, "xulosa": "reyestr grafi kerak"},
    {"toplam": "… bir email", "lotlar": 9, "qizil": 0, "ball_0_dan_katta": 1, "tasodifan_kutilgan_qizil": 0.06, "xulosa": "reyestr grafi kerak"},
    {"toplam": "… bekor qilingan (fosh qilingach)", "lotlar": 27, "qizil": 1, "ball_0_dan_katta": 10, "tasodifan_kutilgan_qizil": 0.18, "xulosa": "eng ishonchli musbatlar"},
])
# Joint registry test with the research session (orginfo public org pages, winner <-> reserve, 2026-12-03):
# case lots vs matched 2-bidder control lots. Source: data/raw/validation/registry_links.csv (local, not committed).
STATUS["registry_test"] = [
    {"boglanish": "Har qanday bog'lanish (manzil, ta'sischi/rahbar, telefon, email)", "real_ishlar_pct": 21.4, "nazorat_pct": 1.0, "real_n": "24/112", "nazorat_n": "1/96"},
    {"boglanish": "… + yangi g'olib (< 180 kun)", "real_ishlar_pct": 25.9, "nazorat_pct": 4.2, "real_n": "29/112", "nazorat_n": "4/96"},
    {"boglanish": "Bir manzil (uy darajasida, 2 = 2A)", "real_ishlar_pct": 11.6, "nazorat_pct": 0.0, "real_n": "13/112", "nazorat_n": "0/96"},
    {"boglanish": "Kesishgan rol (biri rahbar, biri ta'sischi)", "real_ishlar_pct": 8.9, "nazorat_pct": 0.0, "real_n": "10/112", "nazorat_n": "0/96"},
    {"boglanish": "Umumiy ta'sischi", "real_ishlar_pct": 6.3, "nazorat_pct": 1.0, "real_n": "7/112", "nazorat_n": "1/96"},
    {"boglanish": "Umumiy telefon", "real_ishlar_pct": 4.5, "nazorat_pct": 0.0, "real_n": "5/112", "nazorat_n": "0/96"},
    {"boglanish": "Umumiy rahbar", "real_ishlar_pct": 2.7, "nazorat_pct": 0.0, "real_n": "3/112", "nazorat_n": "0/96"},
    {"boglanish": "Umumiy email", "real_ishlar_pct": 1.8, "nazorat_pct": 0.0, "real_n": "2/112", "nazorat_n": "0/96"},
]

# 11. synthetic
sy = json.loads((P / "synthetic_integration.json").read_text(encoding="utf-8"))["results"]
dump("synthetic", [{"daraja": lvl, "bugun_ochiq_data": round(a["faqat_ochiq_data"]["pr_auc"]["mean"], 2),
                    "minimal_4": round(a["minimal_4"]["pr_auc"]["mean"], 2), "barcha_integratsiyalar": round(a["integratsiya_bilan"]["pr_auc"]["mean"], 2),
                    "recall_minimal_4": round(a["minimal_4"]["recall_at_k"]["mean"] * 100), "recall_barcha": round(a["integratsiya_bilan"]["recall_at_k"]["mean"] * 100),
                    "tasodifiy": round(a["base_rate"], 2)} for lvl, a in sy.items()])

# 12. todo
dump("todo", [
    {"vazifa": "Ochiq reyestr grafi: g'olib↔zaxira ta'sischi/rahbar/manzil/telefon/email + o'zgarishlar tarixi", "kim": "do'st sessiya (yig'ish) → Risk (indikator)", "muhimlik": "1 — eng yuqori", "holat": "test bajarildi: real ishlarda 21%, nazoratda 1%; modelga indikator sifatida qo'shish qoldi"},
    {"vazifa": "Reyestr bog'lanishini barcha 500 mln+ lotlar uchun yig'ish (g'olib + zaxira) va indikatorga aylantirish", "kim": "Risk + do'st sessiya", "muhimlik": "1 — eng yuqori", "holat": "rejada (yig'ish ruxsati kerak)"},
    {"vazifa": "Revizor qoidalari: 2 ishtirokchi + narx ≥99,9%; takroriy g'olib–zaxira juftligi; bir kunlik klaster", "kim": "Risk", "muhimlik": "2", "holat": "rejada"},
    {"vazifa": "Lot 452941 uchun bayonnoma qatorlari (narx o'qi bo'sh)", "kim": "do'st sessiya beradi → Risk", "muhimlik": "2", "holat": "kutilmoqda"},
    {"vazifa": "Demo niqobi: barcha firmalar → 'Firma A/B' (tuhmat xavfi)", "kim": "Risk (UI)", "muhimlik": "2", "holat": "rejada"},
    {"vazifa": "Lot kartochkasida 'Guruh G1 →' tugmasi", "kim": "Risk (UI)", "muhimlik": "3", "holat": "rejada"},
    {"vazifa": "Komissiya demo loti 525462 ni tekshirish", "kim": "Risk", "muhimlik": "3", "holat": "rejada"},
    {"vazifa": "Pitch (3 daqiqa), slaydlar, 20 savol-javob — do'st paketini birlashtirish", "kim": "jamoa + Risk", "muhimlik": "1 — eng yuqori", "holat": "qoralama tayyor (do'st sessiya)"},
    {"vazifa": "3 marta to'liq demo mashqi + zaxira video", "kim": "jamoa", "muhimlik": "1 — eng yuqori", "holat": "rejada"},
    {"vazifa": "O'RQ-684/850 moddalari va VM-653 lex.uz havolasini tekshirish", "kim": "jamoa", "muhimlik": "2", "holat": "rejada"},
    {"vazifa": "Usul tuzatishlari: hodisa oynasi ±3 kun, rad etish vaqti, bozor ENKT×hudud", "kim": "Risk", "muhimlik": "3", "holat": "keyingi bosqich"},
    {"vazifa": "ru/en matnlarni ona tilida o'qib chiqish", "kim": "jamoa", "muhimlik": "3", "holat": "rejada"},
    {"vazifa": ".env.example sarlavhasi; bojxonainstitu repo ruxsati", "kim": "Diyorbek / repo egasi", "muhimlik": "3", "holat": "qo'lda"},
])

for _m in STATUS["models"]:
    _m["kalit"] = f"{_m['toplam']} | {_m['sinov']} | {_m['model']}"
STATUS["team"] = [
    {"ism": "Musayev Eldor", "rol": "PM / kapitan", "vazifa": "demo ssenariysi, pitch, ustuvorliklar"},
    {"ism": "Ubaydullayev G'iyosiddin", "rol": "ML muhandis", "vazifa": "skrining modeli, XAI"},
    {"ism": "Ibragimov Diyorbek", "rol": "DevOps / Full stack", "vazifa": "skreper infratuzilmasi, Docker, deploy"},
]
STATUS["generated_at"] = __import__("datetime").datetime.now().isoformat(timespec="minutes")
for d in (P, ROOT / "data" / "demo"):
    (d / "status.json").write_text(json.dumps(STATUS, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print("status.json written")
