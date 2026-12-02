# Benchmark — real labelli kartel ma'lumotlarida train/test

Avtomatik yaratilgan: `python -m ml.train_benchmark`. Seed 42. Labellar — sud/raqobat organi tasdiqlagan kartellar (Imhof & Wallimann; GTI / Fazekas va boshq.). O'zbekiston uchun real label yo'q: bu yerdagi metrikalar chet el ma'lumotida o'lchangan va O'zbekistonga avtomatik o'tmaydi.

## 1. Taklif darajasidagi screenlar — Imhof & Wallimann (Yaponiya, Shveytsariya, Italiya)
Qatorlar: 23,793; kartel ulushi 10.8%. Birlik — 3 firmali koalitsiya bir necha tenderda.

### 1a. FULL — barcha 37 feature
**Imhof FULL — guruhlangan 5-fold CV**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| LightGBM | 0.743 | 0.762 | 0.748 | 0.671 | 0.600 | 0.231 | 0.798 |
| CatBoost | 0.742 | 0.766 | 0.733 | 0.735 | 0.629 | 0.244 | 0.802 |
| XGBoost | 0.740 | 0.752 | 0.736 | 0.724 | 0.621 | 0.242 | 0.799 |
| RandomForest | 0.733 | 0.765 | 0.735 | 0.640 | 0.547 | 0.237 | 0.800 |
| LogisticRegression | 0.657 | 0.670 | 0.608 | 0.669 | 0.541 | 0.351 | 0.760 |
| Rule: mean3cvbid | 0.467 | 0.509 | 0.381 | 0.682 | 0.399 | 0.744 | 0.357 |
| IsolationForest | 0.301 | 0.204 | 0.382 | 0.890 | 0.479 | 0.986 | 0.188 |

Kartel ulushi (test bo'laklari o'rtachasi): 40.5% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 5.

**Imhof FULL — boshqa davlatda test (leave-one-country-out, 3 davlat)**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| Rule: mean3cvbid | 0.593 | 0.833 | 0.433 | 0.752 | 0.462 | 0.549 | 0.634 |
| RandomForest | 0.472 | 0.754 | 0.413 | 0.612 | 0.159 | 0.427 | 0.503 |
| LogisticRegression | 0.471 | 0.813 | 0.428 | 0.573 | 0.165 | 0.379 | 0.539 |
| CatBoost | 0.439 | 0.719 | 0.348 | 0.731 | 0.255 | 0.582 | 0.467 |
| LightGBM | 0.432 | 0.713 | 0.345 | 0.711 | 0.256 | 0.543 | 0.465 |
| XGBoost | 0.393 | 0.666 | 0.344 | 0.726 | 0.256 | 0.581 | 0.410 |
| IsolationForest | 0.314 | 0.513 | 0.252 | 0.997 | 0.352 | 0.997 | 0.330 |

Kartel ulushi (test bo'laklari o'rtachasi): 25.2% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 3.

### 1b. TRANSFER — faqat O'zbekiston bayonnomalaridan hisoblanadigan 3 feature (CV, spread, 1-2 o'rin farqi)
**Imhof TRANSFER — guruhlangan 5-fold CV**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| RandomForest | 0.607 | 0.643 | 0.579 | 0.667 | 0.528 | 0.365 | 0.678 |
| XGBoost | 0.596 | 0.622 | 0.566 | 0.680 | 0.528 | 0.386 | 0.677 |
| CatBoost | 0.593 | 0.628 | 0.570 | 0.690 | 0.533 | 0.384 | 0.688 |
| LightGBM | 0.589 | 0.616 | 0.558 | 0.695 | 0.532 | 0.406 | 0.667 |
| Rule: mean3cvbid | 0.467 | 0.509 | 0.381 | 0.682 | 0.399 | 0.744 | 0.357 |
| LogisticRegression | 0.408 | 0.407 | 0.400 | 0.693 | 0.424 | 0.721 | 0.348 |
| IsolationForest | 0.403 | 0.408 | 0.407 | 0.944 | 0.517 | 0.940 | 0.392 |

Kartel ulushi (test bo'laklari o'rtachasi): 40.5% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 5.

**Imhof TRANSFER — boshqa davlatda test (leave-one-country-out, 3 davlat)**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| Rule: mean3cvbid | 0.593 | 0.833 | 0.433 | 0.752 | 0.462 | 0.549 | 0.634 |
| LogisticRegression | 0.551 | 0.815 | 0.397 | 0.735 | 0.445 | 0.516 | 0.612 |
| XGBoost | 0.488 | 0.790 | 0.529 | 0.517 | 0.395 | 0.226 | 0.552 |
| CatBoost | 0.484 | 0.801 | 0.531 | 0.420 | 0.317 | 0.211 | 0.525 |
| LightGBM | 0.474 | 0.782 | 0.526 | 0.450 | 0.334 | 0.221 | 0.498 |
| RandomForest | 0.459 | 0.785 | 0.534 | 0.494 | 0.350 | 0.234 | 0.515 |
| IsolationForest | 0.410 | 0.568 | 0.279 | 0.971 | 0.372 | 0.861 | 0.519 |

Kartel ulushi (test bo'laklari o'rtachasi): 25.2% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 3.

## 2. Lot darajasi — GTI (7 Yevropa davlati, 73 kartel ishi)
Qatorlar: 15,616; kartel ulushi 41.9%. Guruh — kartel bozori (`cartel_id`).

### 2a. FULL — barcha 24 feature
**GTI FULL — guruhlangan 5-fold CV**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| CatBoost | 0.633 | 0.689 | 0.608 | 0.425 | 0.459 | 0.226 | 0.697 |
| XGBoost | 0.624 | 0.672 | 0.611 | 0.385 | 0.436 | 0.196 | 0.736 |
| LightGBM | 0.620 | 0.691 | 0.615 | 0.383 | 0.426 | 0.192 | 0.704 |
| LogisticRegression | 0.615 | 0.710 | 0.613 | 0.607 | 0.587 | 0.320 | 0.702 |
| RandomForest | 0.591 | 0.620 | 0.623 | 0.282 | 0.356 | 0.116 | 0.729 |
| IsolationForest | 0.486 | 0.500 | 0.411 | 0.999 | 0.573 | 1.000 | 0.499 |
| Rule: lot_bidscount | 0.365 | 0.385 | 0.411 | 1.000 | 0.574 | 0.999 | 0.326 |

Kartel ulushi (test bo'laklari o'rtachasi): 41.1% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 5.

**GTI FULL — boshqa davlatda test (leave-one-country-out, 7 davlat)**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| LogisticRegression | 0.483 | 0.608 | 0.406 | 0.525 | 0.385 | 0.356 | 0.461 |
| CatBoost | 0.465 | 0.591 | 0.356 | 0.264 | 0.276 | 0.218 | 0.461 |
| LightGBM | 0.448 | 0.570 | 0.372 | 0.298 | 0.286 | 0.281 | 0.487 |
| XGBoost | 0.441 | 0.570 | 0.375 | 0.258 | 0.288 | 0.191 | 0.419 |
| RandomForest | 0.430 | 0.538 | 0.428 | 0.170 | 0.206 | 0.092 | 0.428 |
| IsolationForest | 0.390 | 0.485 | 0.369 | 1.000 | 0.513 | 1.000 | 0.360 |
| Rule: lot_bidscount | 0.357 | 0.450 | 0.369 | 1.000 | 0.513 | 0.999 | 0.332 |

Kartel ulushi (test bo'laklari o'rtachasi): 36.9% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 7.

### 2b. TRANSFER — O'zbekiston etender ma'lumotidan hisoblanadigan 4 feature
**GTI TRANSFER — guruhlangan 5-fold CV**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| LogisticRegression | 0.508 | 0.598 | 0.408 | 0.800 | 0.508 | 0.808 | 0.576 |
| IsolationForest | 0.438 | 0.449 | 0.406 | 0.976 | 0.565 | 1.000 | 0.461 |
| CatBoost | 0.381 | 0.381 | 0.375 | 0.505 | 0.409 | 0.616 | 0.297 |
| RandomForest | 0.374 | 0.380 | 0.392 | 0.482 | 0.406 | 0.559 | 0.305 |
| XGBoost | 0.369 | 0.379 | 0.388 | 0.512 | 0.416 | 0.594 | 0.267 |
| LightGBM | 0.368 | 0.365 | 0.368 | 0.475 | 0.391 | 0.603 | 0.294 |
| Rule: lot_bidscount | 0.365 | 0.385 | 0.411 | 1.000 | 0.574 | 0.999 | 0.326 |

Kartel ulushi (test bo'laklari o'rtachasi): 41.1% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 5.

**GTI TRANSFER — boshqa davlatda test (leave-one-country-out, 7 davlat)**

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | FPR | Precision@10% |
|---|---|---|---|---|---|---|---|
| IsolationForest | 0.418 | 0.509 | 0.369 | 0.990 | 0.510 | 0.991 | 0.387 |
| LogisticRegression | 0.385 | 0.482 | 0.349 | 0.862 | 0.466 | 0.927 | 0.375 |
| LightGBM | 0.378 | 0.432 | 0.343 | 0.453 | 0.339 | 0.501 | 0.334 |
| CatBoost | 0.377 | 0.442 | 0.338 | 0.472 | 0.343 | 0.515 | 0.303 |
| XGBoost | 0.359 | 0.407 | 0.335 | 0.467 | 0.335 | 0.544 | 0.292 |
| Rule: lot_bidscount | 0.357 | 0.450 | 0.369 | 1.000 | 0.513 | 0.999 | 0.332 |
| RandomForest | 0.344 | 0.401 | 0.314 | 0.402 | 0.310 | 0.509 | 0.312 |

Kartel ulushi (test bo'laklari o'rtachasi): 36.9% — PR-AUC shu darajadan yuqori bo'lsa, model tasodifiydan yaxshi. Bo'laklar soni: 7.

- Diqqat: boshqa davlatda testda oddiy qoida (Rule: mean3cvbid, PR-AUC 0.593) eng yaxshi ML modelidan (LogisticRegression, 0.551) yuqori. Ya'ni yangi bozorda oddiy screen ishonchliroq.
## 3. Tanlangan modellar va O'zbekiston ma'lumotiga qo'llash
Tanlash qoidasi: TRANSFER feature'lar bilan **boshqa davlatda test** PR-AUC eng yuqori model (yangi bozorda ishlash — O'zbekiston uchun eng halol ko'rsatkich).
- Taklif screen modeli: **LogisticRegression** (LOCO PR-AUC 0.551)
- Lot modeli: **LogisticRegression** (LOCO PR-AUC 0.385)

O'zbekiston bayonnomalari (≥2 malakali taklif): 660 lot. Model ehtimoli guruhlar bo'yicha (mediana):

| Guruh | Lotlar | Ehtimol mediana | Ehtimol ≥ 0.5 ulushi |
|---|---|---|---|
| anchor | 2 | 0.975 | 100.0% |
| control | 85 | 0.622 | 63.5% |
| random | 145 | 0.873 | 73.1% |
| suspicious | 428 | 0.982 | 97.2% |

O'zbekiston etender lotlari: 88,945. Lot modeli ehtimoli: mediana 0.511, ≥0.5 ulushi 54.5%.

## 4. Xulosa va cheklovlar
- FULL va TRANSFER farqi O'zbekiston ma'lumotida qaysi ma'lumot yetishmasligini ko'rsatadi.
- Boshqa davlatda test natijasi guruhlangan CV'dan past bo'lsa, bu modelni yangi bozorga ko'chirish qiyinligini bildiradi (Huber & Imhof ham shuni qayd etgan). Shuning uchun O'zbekiston ballari **xavf ko'rsatkichi** sifatida ishlatiladi, aniqlik da'vosi qilinmaydi.
- Yakuniy qizil/yashil chegarasi jamoa bilan precision–recall asosida kelishiladi. O'zbekiston bo'yicha real validatsiya uchun qo'mitaning tasdiqlangan ishlari kerak (pilot bosqich).

## 5. Placebo testi
Savol: firmalar bir-biridan mustaqil qatnashganda bayonnoma juftlik/tarix signallari tasodifan qanchalik tez-tez yonardi?
Reproduce: `python -m ml.placebo` (K=200 permutatsiya, seed 42, ~1 daqiqa) → `data/processed/placebo_results.json`.

Usul: 4 signal (`perennial_runner_up` — binomial versiya, `cover_pair`, `decorative_bidder`, `commission_concentration`) `engine_v2` bilan bir xil chegaralar va "faqat oldingi kunlar" mantiqi bilan qayta yozilgan. Haqiqiy ma'lumotda engine bilan moslik 100% (1,041 lot, 4 signal). Har permutatsiyada firma nomlari bir qatlam ichida lotlar o'rtasida aralashtiriladi; narx, g'olib/zaxira belgisi, malaka va vaqt o'z qatorida qoladi. Bir lotda bitta firma ikki marta uchramaydi. Asosiy qatlam: buyurtmachi turi × malakali takliflar soni × oy (74 qatlam). Qattiqroq tekshiruv: buyurtmachi STIR × takliflar soni, ya'ni firmalar o'z buyurtmachisida qoladi va geografiya saqlanadi (466 qatlam, 329 lot yakka qatlamda, shuning uchun aralashtirilmaydi). Bayonnomali lotlar: 1,065.

### 5a. Asosiy natija (buyurtmachi turi × takliflar soni × oy)
| Signal | Kuzatilgan | Placebo o'rtacha | Placebo 95% oraliq | p | FP ulushi (placebo/kuzatilgan) | Signal yongan buyurtmachilar |
|---|---|---|---|---|---|---|
| perennial_runner_up | 94 (8.83%) | 4.5 (0.42%) | 0–2.54% | 0.010 | 4.8% | **1** |
| cover_pair | 60 (5.63%) | 5.3 (0.50%) | 0–1.50% | 0.005 | 8.8% | 41 |
| decorative_bidder | 65 (6.10%) | 46.1 (4.33%) | 1.50–6.77% | 0.189 | **70.9%** | 20 |
| commission_concentration | 93 (8.73%) | 0.0 | 0–0% | 0.005 | 0% | **3** |

Qattiq tekshiruv (firmalar o'z buyurtmachisida): cover_pair placebo 3.03% (oraliq 1.88–4.42%), FP ulushi 53.7%, p=0.005. decorative_bidder placebo 3.28% (1.41–6.11%), p=0.040, kuzatilgan qiymat oraliqning yuqori chegarasida. perennial_runner_up placebo 0.71%, p=0.015. commission_concentration placebo 0.18%, p=0.005.

### 5b. Klasterlash: signallar bitta buyurtmachida to'plangan
| Signal | Yonishlar | Buyurtmachilar | Eng katta buyurtmachi ulushi | Top-3 ulushi |
|---|---|---|---|---|
| perennial_runner_up | 94 | 1 | 100% | 100% |
| commission_concentration | 93 | 3 | 97.8% (91 ta) | 100% |
| decorative_bidder | 65 | 20 | 58.5% (38 ta) | 66.2% |
| cover_pair | 60 | 41 | 11.7% (7 ta) | 23.3% |

Bitta viloyat buyurtmachisi (bayonnoma namunasida 171 lot, ko'pi shartnomadan oldingi guruhdan) perennial_runner_up yonishlarining hammasini va commission_concentration yonishlarining 91 tasini beradi. Shuning uchun asosiy placebo nisbatlari (×20 va undan katta) **bitta buyurtmachidagi klaster** tasodifdan tashqarida ekanini ko'rsatadi, butun bozorga tegishli naqshni emas. Klaster darajasida (signal yongan buyurtmachilar soni, placebo bilan solishtirganda): perennial 1 ta, placeboda 1.1 ta [0–8], p=0.33; decorative 20 ta, placeboda 19.2 ta [10–28], p=0.51; cover_pair 41 ta, placeboda 2.1 ta [0–5], p=0.005; commission 3 ta, placeboda 0 ta, p=0.005.

### 5c. O'sha buyurtmachisiz qayta hisoblash (894 lot, 171 lot chiqarildi)
| Signal | Kuzatilgan | Placebo o'rtacha | 95% oraliq | p | FP ulushi | Buyurtmachilar |
|---|---|---|---|---|---|---|
| perennial_runner_up | 0 | 0.14 | 0–0.22% | 1.000 | — | 0 |
| cover_pair | 53 (5.93%) | 0.42 (0.05%) | 0–0.22% | 0.005 | 0.8% | 40 |
| decorative_bidder | 27 (3.02%) | 12.5 (1.39%) | 0.78–2.35% | 0.005 | 46.1% | 19 |
| commission_concentration | 2 (0.22%) | 0.0 | 0–0% | 0.005 | 0% | 2 |

### 5d. 2 ishtirokchili juftliklar testi
Aynan 2 ta malakali taklifi bor lotlar; kamida 3 marta birga qatnashgan juftliklar. Kuzatilgan: 33 juftlik (placebo 13.4 [10–16], p=0.005), ulardan 23 tasida (69.7%) har safar bitta firma yutgan. Placeboda bu ulush 10.3% [0–30.8%], p=0.005; tanga tashlash bo'yicha kutilgan ulush 17.1%. Firmalar o'z buyurtmachisida qolgan holatda: placebo 12.0% [0–25%], p=0.005. O'sha bitta buyurtmachisiz: 29 juftlik, 20 tasida (69.0%) doim bitta firma yutgan. Placeboda esa 3 marta birga qatnashgan juftlik umuman paydo bo'lmadi.

**Xulosa:**
- `cover_pair` va juftlik testi bir nechta buyurtmachi bo'yicha tasodifdan tashqarida va bitta buyurtmachiga bog'liq emas. Biroq firmalar o'z buyurtmachisida qolgan holatda cover_pair yonishlarining taxminan yarmi (53.7%) tasodif bilan ham tushuntiriladi.
- `decorative_bidder` butun namunada placebo oralig'i ichida. Sababi shuki, yutqazgan malakali takliflarning 50.6% i boshlang'ich narxning ≥99% iga teng. Klaster chiqarilgach signal tasodifdan yuqori (p=0.005), lekin yonishlarning ~46% i tasodifiy.
- `perennial_runner_up` va `commission_concentration` faqat bitta buyurtmachidagi klasterni ko'rsatadi. Bu klaster tekshiruvga tavsiya etiladi, lekin bozorga umumlashtiriladigan naqsh emas.
- Placebo "firma kimligi natijaga bog'liq emas" degan farazni tekshiradi. Bir firmaning doimiy arzonligi (samaradorlik) ham bu farazni buzadi. Demak, signal faqat **tekshiruvga tavsiya etiladi**, ayblov emas.

## 6. Raqobat effekti va potentsial tejash
Reproduce: `python -m ml.entry_effect` (bootstrap 200, seed 42, ~3 daqiqa) → `data/processed/entry_effect.json`. Har safar `engine_v2` qayta ishga tushirilgandan keyin `python -m ml.entry_effect --savings-only` (~1 daqiqa) pul qismini yangilaydi.

Ma'lumot: etender, so'mdagi lotlar, har savdoga bitta bitim (86,852). price_drop [0, 0.95] oralig'idan tashqari bo'lgan 165 lot olib tashlandi.
Bozor ta'rifi: asosiy holatda **buyurtmachi STIR**. icppa mahsulot guruhi (enktCodes, 2 daraja, masalan "66.30") etenderga lot raqami orqali aniq ulanadi (buyurtmachi mosligi 99.8%), lekin faqat 10,444 savdoni (2025-noyabrdan) qamraydi. Shu sababli u robustlik tekshiruvi sifatida ishlatildi.
Model: price_drop ~ ishtirokchilar soni + bozor FE + oy FE. Ishonch oraliqlari (CI) bozorlar bo'yicha klaster-bootstrap orqali olingan.

| Spetsifikatsiya | Lotlar | Bozorlar | +1 ishtirokchi | 2 → 3 | 2 → 4+ |
|---|---|---|---|---|---|
| **Asosiy: buyurtmachi FE + oy FE** | 85,320 | 4,453 | **+3.36 p.p.** [2.92; 3.79] | +4.07 [3.34; 4.93] | **+11.43 p.p.** [9.80; 13.16] |
| + log(boshlang'ich narx) | 85,320 | 4,453 | +3.49 [3.05; 3.92] | +4.27 [3.58; 5.09] | +11.84 [10.27; 13.48] |
| icppa kichik to'plami, buyurtmachi FE | 9,819 | 1,016 | — | +5.50 [3.47; 7.18] | +17.17 [12.17; 21.40] |
| icppa kichik to'plami, buyurtmachi × mahsulot guruhi FE | 7,809 | 1,243 | +6.18 [4.05; 7.93] | +6.40 [3.63; 9.06] | +19.50 [12.88; 24.92] |

Batafsil (asosiy FE, 2 ishtirokchiga nisbatan): 3 → +4.1, 4 → +8.4, 5 → +12.2, 6 → +16.0, 7 → +16.6, 8+ → +18.9 p.p. Bitta buyurtmachi ichida bitta ishtirokchili lotlarda pasayish 2 ishtirokchiliga nisbatan 4.2 p.p. kamroq [2.0; 6.7] (536 lot). +1 ishtirokchi effekti faqat n ≥ 2 lotlarda (n 10 da cheklangan) hisoblangan.

Hodisa tahlili (event study): "ilgari ko'rilmagan ishtirokchi" faqat yutqazganlar ma'lum bo'lgan bayonnomalarda (1,065 lot) aniqlanadi. etender bitimlarida faqat g'olib ma'lum, shuning uchun bu toza shaklda **aniqlab bo'lmaydi**. Proksi sifatida bir firma buyurtmachida 3 marta ketma-ket yutgandan keyin keyingi lotni yangi firma yutgan hollar (352 bozor) olindi; taqqoslash guruhi — o'sha firma yana yutgan hollar (588 bozor). Keyingi 3 lot va oldingi 3 lot o'rtasidagi pasayish farqi: DiD **+1.17 p.p.** [0.10; 2.33]. Ishtirokchilar soni farqi +0.10 [−0.05; +0.25], ya'ni statistik ahamiyatsiz.

### Potentsial tejash (TAXMIN, isbotlangan zarar emas)
Formula: start × max(0, 4+ ishtirokchida kutilgan pasayish − haqiqiy pasayish). Kutilgan qiymat = bozor FE + oy FE + β(4+). Ehtiyotkor variant faqat raqobat effektini oladi: start × max(0, β(4+) − β(n)). Oraliq koeffitsientlarning bootstrap taqsimotidan (2.5–97.5%) olingan. Qizil lotlar `lot_scores.parquet` holatiga (model v2: 100 ballik tizim, kamida 2 indikator + kunlik sig'im; 2026-12-02 23:44) bog'liq va engine qayta ishga tushganda o'zgaradi.

| To'plam | Lotlar | Boshlang'ich summa, mlrd so'm | Asosiy taxmin, mlrd so'm | Ehtiyotkor, mlrd so'm |
|---|---|---|---|---|
| Qizil lotlar (2023-05 – 2026-12) | 4,214 | 1,974.06 | **338.18** [318.08; 361.40] | 238.03 [218.82; 259.49] |
| Qizil, shartnomadan oldin ("Баённома шакллантирилган") | 141 | 67.66 | **12.06** [11.39; 12.82] | 8.25 [7.57; 8.99] |
| Kontekst: barcha kam raqobatli lotlar (n ≤ 2, pasayish < 1%) | 20,016 | 10,618.84 | 1,796.16 [1,676.44; 1,929.85] | 1,243.93 [1,088.79; 1,417.14] |
| Kontekst: kam raqobatli, shartnomadan oldin | 296 | 341.38 | 62.91 [59.24; 67.02] | 39.82 [34.70; 45.45] |

**Xulosa:**
- Bir bozorda har bir qo'shimcha ishtirokchi narxni boshlang'ich narxga nisbatan o'rtacha ~3.4 p.p. ko'proq tushiradi. 2 ishtirokchidan 4+ ga o'tish ~11.4 p.p. pasayish beradi.
- Bu bog'liqlik kuzatuv ma'lumotiga asoslangan, randomizatsiya qilinmagan. Ko'p ishtirokchini jalb qiladigan lotlar boshqa jihatlardan ham farq qilishi mumkin. Shu sababli tejash summasi **potentsial tejash taxmini** hisoblanadi, isbotlangan zarar emas.
- Mahsulot guruhi ham hisobga olinsa (2025-noyabrdan keyingi lotlar), effekt kattaroq chiqadi (+19.5 p.p.). Demak, asosiy baho ehtiyotkor tomonda.
