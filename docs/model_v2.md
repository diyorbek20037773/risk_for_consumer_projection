# Model v2 — O'zbekiston signallari

Avtomatik: `python -m ml.engine_v2`. Qoidalar: faqat oldingi ma'lumot; kalibrlash 2025-06-01 gacha muzlatilgan; IsolationForest olib tashlangan (benchmark: tasodifiy darajada).

## Og'irliklar (ma'lumotdan)

lift = shubhali guruhdagi ulush / tasodifiy guruhdagi ulush (bayonnoma namunasi). Narx orqali aniqlangan signallar og'irligi 2 ga bo'lingan (tanlash qoidasiga yaqin).

| Signal | Yo'nalish | Manba | Shubhali | Taqqoslash | Lift | Og'irlik |
|---|---|---|---|---|---|---|
| perennial_runner_up | A | bayonnoma namunasi | 18.0% | 2.7% | 6.06 | 2.50 |
| commission_concentration | B | bayonnoma namunasi | 12.6% | 2.0% | 5.48 | 2.45 |
| cover_pair | A | bayonnoma namunasi | 25.2% | 2.7% | 8.49 | 1.25 (½) |
| decorative_bidder | A | bayonnoma namunasi | 16.4% | 0.0% | 49.63 | 1.25 (½) |
| captive_customer | B | butun lotlar (12 oy) | 4.9% | 2.3% | 2.09 | 1.06 |
| low_comp_no_drop | B | ekspert (doiraviy) | 80.0% | 18.5% | — | 0.50 |
| drop_below_expected | B | ekspert (doiraviy) | 0.0% | 7.5% | — | 0.50 |
| winner_never_discounts | B | ekspert (doiraviy) | 14.1% | 4.0% | — | 0.50 |
| subjective_decides | B | bayonnoma namunasi | 16.8% | 12.7% | 1.31 | 0.39 |
| handoff_repeat | A | butun lotlar (12 oy) | 0.2% | 0.2% | 1.15 | 0.20 |
| repeat_pair | B | butun lotlar (12 oy) | 42.6% | 38.7% | 1.10 | 0.14 |
| single_bidder | B | butun lotlar (12 oy) | 0.0% | 3.4% | 0.00 | 0.00 |
| vat_anomaly | A | bayonnoma namunasi | 2.3% | 2.7% | 0.82 | 0.00 |
| fast_submissions | A | bayonnoma namunasi | 6.5% | 12.0% | 0.54 | 0.00 |

## Natija

- Baholangan lotlar: 88,945; qizil (ball ≥ 70): 105 (0.1%). Bu ulush oldindan belgilanmagan — signallar va og'irliklardan kelib chiqqan.
- Bayonnomasi bor lotlar: 671; ulardan qizil: 105.
- Ishtirokchilar o'rtasidagi ball ≥ 70: 90; buyurtmachi bilan ball ≥ 70: 57.
- Chegara 70 vaqtinchalik: real aniqlik qo'mitaning tasdiqlangan ishlari bilan pilotda o'lchanadi.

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
