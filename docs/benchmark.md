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
