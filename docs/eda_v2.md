# EDA v2 — bayonnomalar va labelli datasetlar

> **Eslatma:** bu jadvallar tavsifiy — butun bayonnoma namunasi bo'yicha bir martada hisoblangan (firmaning keyingi lotlari ham kiradi). Ballga kirmaydi; modeldagi signallar faqat oldingi ma'lumotdan (`ml/engine_v2.py`). Model'dagi doimiy 2-o'rin: oldin ≥ 3 ta bayonnomada qatnashgan, ≥ 2 marta zaxira g'olib bo'lgan va binomial test bo'yicha kutilganidan kam yutgan (p < 0,05).

Avtomatik yaratilgan: `python scripts/eda_protocols.py`. Barcha raqamlar xavf signallari bo'yicha statistika, ayblov emas.

## A. Bayonnomalar (taklif darajasi)
Parsed lots: 665 / 665; bids: 1,595
Firms that are reserve winner in >=3 lots and never win (in this sample): 24

| Guruh | Lotlar | Yutqazgan narx ≥ 99% boshlang'ich | 1-2 o'rin farqi (mediana) | Bir xil jami narx | Bir xil texnik ball | Takliflar ≤ 10 daq farq | Min. farq (mediana, daq) | QQS anomaliyasi | Chetlatilganlar ulushi | Doimiy 2-o'rin ishtirokida |
|---|---|---|---|---|---|---|---|---|---|---|
| anchor | 2 | 50.0% | 0.6% | 50.0% | 0.0% | 0.0% | 2,800 | 0.0% | 33.3% | 100.0% |
| control | 85 | 21.2% | 10.3% | 1.2% | 48.2% | 3.5% | 448 | 1.2% | 5.7% | 1.2% |
| random | 150 | 44.7% | 3.4% | 4.7% | 40.7% | 8.0% | 220 | 2.7% | 9.2% | 6.7% |
| suspicious | 428 | 87.6% | 0.2% | 4.2% | 29.4% | 5.8% | 214 | 2.3% | 4.6% | 25.7% |

Feature turlari (bayonnoma): numerical — loser_to_start, winner_to_start, gap_1_2, cv, min_gap_min, disqualified_share, n_qualified; binary — identical_totals, identical_tech, vat_anomaly, perennial_runner_up; categorical — eval_method (ball/narx), customer_type, region (icppa join).

## B. Tashqi labelli datasetlar
Imhof & Wallimann: 23,793 rows; numerical features: 37; categorical: Country
| Davlat | Qatorlar | Kartel ulushi |
|---|---|---|
| Italy | 20,251 | 7.3% |
| Japan | 2,000 | 10.3% |
| Switerland | 1,542 | 58.1% |

Kartel va kartel bo'lmagan guruhlar mediana farqi (ajratuvchi screenlar):
| Screen | Kartel emas (mediana) | Kartel (mediana) |
|---|---|---|
| mean3cvbid | 28.9649 | 4.8261 |
| mean3Spread | 1.0257 | 0.1028 |
| mean3RDnorm | 1.0880 | 1.0503 |
| mean3Diffperc | 50.4105 | 5.2751 |
| mean3skew1 | -0.1978 | -0.1112 |
| mean3Kolmo_stat | 6.9825 | 40.3698 |

GTI: 15,616 contracts, 7 countries, 73 cartel ids, cartel share 41.9%; numerical features 24, categorical: country, cpv2_smp, buyer_id, bidder_id
| Feature | Kartel emas (mediana) | Kartel (mediana) | Bo'sh qiymat |
|---|---|---|---|
| lot_bidscount | 4.000 | 6.000 | 0.0% |
| singleb_avg | 0.249 | 0.249 | 0.0% |
| relative_value | 0.918 | 0.918 | 0.0% |
| bid_issubcontracted_avg | 0.086 | 0.092 | 0.0% |
| buyer_avg_bidder_yearly | 0.575 | 0.667 | 0.0% |
| contract_count_bidder_yearly | 42.000 | 22.000 | 0.0% |
| MAD_buyer | 0.031 | 0.031 | 0.0% |
