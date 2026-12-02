# PU learning — joriy lot naqshlari

> **Asosiy ta'rif (jamoa qarori, 2026-12-02):** PU learning amaliyotda **"kimni birinchi tekshirish kerak?"** degan savolga javob beradi. **"Kim aybdor?"** degan savolga javob bermaydi. UI'da, PDF'da va pitch'da faqat tekshiruv navbatini tartiblash vositasi sifatida taqdim etiladi — ehtimol yoki ayblov emas. `pu_score` = g(x), faqat tartib uchun (kalibrlanmagan).

Avtomatik: `python -m ml.pu_model`. Elkan & Noto (2008).

- Lotlar: 1,041; P (tarixdan musbat): 206 (19.8%); U (noma'lum): 835.
- Model faqat JORIY lot belgilaridan o'rganadi (14 ta): narxlar, vaqt, ishtirokchilar, malaka, baholash usuli.
- Bo'linish: StratifiedGroupKFold (buyurtmachi bo'yicha) — bitta buyurtmachining partiyasi train va testga bo'linmaydi.

| Model | PR-AUC (P vs U, out-of-fold) | ROC-AUC |
|---|---|---|
| CatBoost (tanlandi) | 0.342 | 0.629 |
| LogisticRegression | 0.253 | 0.604 |

Tasodifiy daraja (P ulushi): 0.198. c = 0.316. PR-AUC bu yerda P va U ni ajratish bo'yicha pastki chegara (U ichida ham kartel bo'lishi mumkin).

## Eng muhim naqshlar (SHAP)

| Feature | O'rtacha ta'sir |
|---|---|
| tech_spread | 0.791 |
| min_gap_min | 0.470 |
| loser_to_start | 0.466 |
| price_drop | 0.349 |
| n_qualified | 0.232 |
| winner_to_start | 0.225 |
| cv | 0.212 |
| gap_1_2 | 0.187 |
| n_participants | 0.139 |
| eval_ball | 0.124 |

## Guruhlar bo'yicha PU ball

| Guruh | Lotlar | O'rtacha ball | Ball ≥ 0.5 |
|---|---|---|---|
| anchor | 2 | 0.321 | 50.0% |
| control | 85 | 0.190 | 5.9% |
| precontract | 376 | 0.250 | 17.3% |
| random | 150 | 0.237 | 15.3% |
| suspicious | 428 | 0.207 | 7.5% |

Cheklov: P tarixiy signallardan olingan (haqiqiy label emas). Real aniqlik qo'mitaning tasdiqlangan ishlari bilan pilotda o'lchanadi.
