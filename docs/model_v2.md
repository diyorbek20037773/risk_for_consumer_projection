# Model v2 — O'zbekiston signallari

Avtomatik: `python -m ml.engine_v2`. Qoidalar: faqat oldingi ma'lumot; kalibrlash 2025-06-01 gacha muzlatilgan; IsolationForest olib tashlangan (benchmark: tasodifiy darajada).

## Og'irliklar (ma'lumotdan, doiraviylik tuzatilgan)

Faqat TANLANMAGAN lotlar (tasodifiy + shartnomagacha bayonnomalar; lot signallari uchun 12 oylik barcha lotlar). Natija: 'raqobatsiz natija' (≤3 ishtirokchi va narx < 1% tushgan). Bog'liqlik: buyurtmachi turi × lot hajmi qatlamlari ichida Mantel–Haenszel odds ratio; w = clip(log2 OR, 0, 2,5) × m/(m+30), m — signal yongan MUSTAQIL buyurtmachilar soni (bitta buyurtmachining 90 loti — bitta holat, 90 ta dalil emas; < 10 yonish — 0). Juftlik/tarix signallari (doimiy 2-o'rin, komissiya konsentratsiyasi, soxta juftlik, bezak taklif) og'irligi placebo testidan: kuzatilgan ÷ tasodifiy (qattiqroq nol gipoteza), xuddi shu m/(m+30) bilan; tasodifdan farqsiz bo'lsa — 0; narx orqali aniqlanganlari 0,5 dan oshmaydi. Narx/raqobat orqali aniqlangan lot signallari va rad etish zanjiri — 0,5 lik ekspert og'irligi (tashqi benchmark).

| Signal | Yo'nalish | Manba | Yonish soni | Buyurtmachilar | MH odds ratio | Og'irlik | Ball (100 dan) |
|---|---|---|---|---|---|---|---|
| low_comp_no_drop | B | tashqi benchmark (narx skrininglari) | 20,016 | 3,312 | — | 0.50 | 11 |
| single_bidder | B | tashqi benchmark (narx skrininglari) | 544 | 169 | — | 0.50 | 11 |
| winner_never_discounts | B | tashqi benchmark (narx skrininglari) | 4,705 | 1,211 | — | 0.50 | 11 |
| drop_below_expected | B | tashqi benchmark (narx skrininglari) | 7,681 | 2,438 | — | 0.50 | 11 |
| handoff_repeat | A | ekspert (VM-653 №25; y o'lchay olmaydi) | 285 | 146 | — | 0.50 | 11 |
| cover_pair | A | placebo testi (kuzatilgan ÷ tasodifiy), x1.8, p=0.005 | 60 | 41 | — | 0.50 | 11 |
| refusal_ring | A | ekspert (VM-653 №25; y o'lchay olmaydi) | 801 | 196 | — | 0.50 | 11 |
| fast_submissions | A | tanlanmagan bayonnomalar (MH) | 46 | 38 | 1.46 | 0.31 | 7 |
| registered_same_period | A | tanlanmagan bayonnomalar (MH) | 17 | 16 | 1.72 | 0.27 | 6 |
| commission_concentration | B | placebo testi (kuzatilgan ÷ tasodifiy), x39.1, p=0.005 | 93 | 3 | — | 0.23 | 5 |
| captive_customer | B | lotlar, 12 oy CAL_END gacha (MH) | 726 | 113 | 1.07 | 0.08 | 2 |
| perennial_runner_up | A | placebo testi (kuzatilgan ÷ tasodifiy), x11.7, p=0.015 | 94 | 1 | — | 0.08 | 2 |
| repeat_pair | B | lotlar, 12 oy CAL_END gacha (MH) | 6,716 | 522 | 0.80 | 0.00 | 0 |
| vat_anomaly | A | tanlanmagan bayonnomalar (MH), kam | 8 | 7 | 2.60 | 0.00 | 0 |
| decorative_bidder | A | placebo: tasodifdan farqsiz, x1.4, p=0.189 | 65 | 19 | — | 0.00 | 0 |
| subjective_decides | B | tanlanmagan bayonnomalar (MH), kam | 6 | 6 | 2.57 | 0.00 | 0 |
| inn_history | A | tanlanmagan bayonnomalar (MH) | 196 | 50 | 0.23 | 0.00 | 0 |
| same_address | A | tanlanmagan bayonnomalar (MH), kam | 4 | 4 | 4.11 | 0.00 | 0 |
| near_address | A | tanlanmagan bayonnomalar (MH), kam | 0 | 0 | 7.58 | 0.00 | 0 |
| new_firm_winner | B | tanlanmagan bayonnomalar (MH), kam | 9 | 9 | 2.17 | 0.00 | 0 |
| customer_supplier_address | B | tanlanmagan bayonnomalar (MH), kam | 0 | 0 | 7.58 | 0.00 | 0 |
| brand_in_spec | B | tanlanmagan bayonnomalar (MH), kam | 4 | 4 | 5.91 | 0.00 | 0 |
| info_leak | B | tanlanmagan bayonnomalar (MH), kam | 1 | 1 | 10.39 | 0.00 | 0 |

## 100 ballik tizim

Har bir indikator balli = 100 × og'irlik / barcha og'irliklar yig'indisi (100 = barcha tasdiqlangan indikatorlar yongan). Lot balli = yongan indikatorlar ballari yig'indisi. Og'irligi 0 bo'lgan indikatorlar sabab sifatida '(kuzatuvda)' belgisi bilan ko'rsatiladi, ball bermaydi.

## Natija (sig'imga bog'langan navbat)

- Sig'im: 10 inspektor × 8 lot = kuniga 80 lot (foydalanuvchi qarori, 2026-12-02). Qizil = boshlang'ich narx ≥ 500 mln so'm VA kamida 2 ta ball beruvchi indikator yongan VA shu kungi navbatga (ball bo'yicha tartib) sig'gan lot. Qat'iy ball chegarasi yo'q.
- Kuniga lotlar: mediana 65; ulardan indikatorli: mediana 20, 90-persentil 59. Sig'imdan oshgan kunlar: 42 / 1213.
- Baholangan lotlar: 88,945; qizil: 569 (0.6%).
- Bayonnomasi bor lotlar: 1,047; ulardan qizil: 39.
- Ball taqsimoti: ≥10: 30,034, ≥20: 3,762, ≥30: 300, ≥40: 2, ≥50: 0.

## Kalibrlash (muzlatilgan)

```
{
 "cal_end": "2025-06-01",
 "expected_drop": {
  "1": 0.0874,
  "2": 0.0144,
  "3": 0.0347,
  "4": 0.0719,
  "5": 0.1111,
  "6": 0.1666,
  "7": 0.1797,
  "8": 0.2503
 },
 "drop_dev_q10": -0.0347
}
```
