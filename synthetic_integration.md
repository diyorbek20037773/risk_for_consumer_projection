# Sintetik ssenariy: integratsiyadan keyin (VM-653, 4-band)

> **SINTETIK.** Bu real aniqlik emas. Yopiq ma'lumotlar (ta'sischilar, qarindoshlik, IP, ERI, soliq, bojxona) bizda yo'q; ular haqiqiy lotlar ustiga sun'iy qo'shilgan. Natija quyidagi taxminlarga bog'liq. Real aniqlik pilotda qo'mitaning tasdiqlangan ishlari bilan o'lchanadi.

## Qanday qurilgan

- Asos: 86,852 ta HAQIQIY lot (buyurtmachi, g'olib, ishtirokchilar soni, joriy 100 ballik indikatorlar).
- Yashirin guruhlar ulushi qo'mitaning 2025-yilgi natijasidan: ishtirokchilar o'rtasida 3.0% (685 / 23 000), buyurtmachi–ishtirokchi 0.27% (61 / 23 000) — `docs/sources.md` #1.
- Firmalar taxallus bilan (SF-xxxxxx); real firma nomi sintetik qatlamda ishlatilmaydi.
- Begunoh shovqin: buxgalteriya byurolari umumiy IP/manzil, umumiy telefon, tasodifiy qarindoshlik, oddiy savdo, umumiy brokerlar.
- Model: logistik regressiya, 5 qatlamli StratifiedGroupKFold (buyurtmachi bo'yicha guruh), 3 ta seed.
- k = joriy qizil ulushi (4.8%) — navbat hajmi o'zgarmaydi.

## Guruh yashirinish darajalari (taxmin, maqsadli raqamga moslanmagan)

| Daraja | founder | relative | ip | esign | phone | einvoice | customs | official | missing |
|---|---|---|---|---|---|---|---|---|---|
| oson | 0.80 | 0.30 | 0.70 | 0.40 | 0.50 | 0.60 | 0.30 | 0.80 | 0.00 |
| o'rta | 0.25 | 0.50 | 0.30 | 0.10 | 0.30 | 0.50 | 0.20 | 0.50 | 0.10 |
| qiyin | 0.05 | 0.25 | 0.10 | 0.02 | 0.10 | 0.30 | 0.10 | 0.25 | 0.25 |

## Natija

| Daraja | Ma'lumot | PR-AUC | ROC-AUC | Precision@k | Recall@k |
|---|---|---|---|---|---|
| oson | faqat ochiq data (bugun) | 0.03 [0.03–0.03] | 0.50 | 0.04 | 0.06 |
| oson | minimal 4 integratsiya (sintetik) | 0.90 [0.89–0.91] | 0.93 | 0.62 | 0.90 |
| oson | barcha integratsiyalar (sintetik) | 0.98 [0.97–0.99] | 0.98 | 0.68 | 0.98 |
| oson | tasodifiy daraja | 0.03 | 0.50 | 0.03 | 0.05 |
| o'rta | faqat ochiq data (bugun) | 0.03 [0.03–0.04] | 0.50 | 0.03 | 0.04 |
| o'rta | minimal 4 integratsiya (sintetik) | 0.68 [0.64–0.70] | 0.80 | 0.47 | 0.66 |
| o'rta | barcha integratsiyalar (sintetik) | 0.82 [0.75–0.90] | 0.88 | 0.57 | 0.81 |
| o'rta | tasodifiy daraja | 0.03 | 0.50 | 0.03 | 0.05 |
| qiyin | faqat ochiq data (bugun) | 0.03 [0.03–0.03] | 0.49 | 0.03 | 0.04 |
| qiyin | minimal 4 integratsiya (sintetik) | 0.31 [0.30–0.33] | 0.62 | 0.23 | 0.32 |
| qiyin | barcha integratsiyalar (sintetik) | 0.49 [0.46–0.51] | 0.72 | 0.35 | 0.49 |
| qiyin | tasodifiy daraja | 0.03 | 0.50 | 0.03 | 0.05 |

## Qaysi integratsiya eng ko'p foyda beradi ('o'rta' daraja, logistik koeffitsient)

| Manba | Guruhlarda | Begunohlarda | Koeffitsient |
|---|---|---|---|
| Umumiy ta'sischi (registr) | 23.8% | 0.00% | 6.90 |
| Ta'sischilar qarindosh (FHDY) | 40.1% | 0.00% | 7.81 |
| Takliflar bir IP manzildan (UZEX) | 21.8% | 0.01% | 6.05 |
| Bir ERI egasi imzolagan (UZEX) | 7.7% | 0.00% | 5.58 |
| Umumiy telefon (soliq/registr) | 21.1% | 0.00% | 4.91 |
| O'zaro e-faktura savdosi (soliq) | 30.5% | 0.11% | 5.01 |
| Umumiy bojxona brokeri (bojxona) | 15.2% | 0.17% | 4.68 |
| Buyurtmachi mas'uli g'olib ta'sischisining qarindoshi | 1.5% | 0.00% | 5.79 |

## Ma'nosi

- Bugungi ochiq ma'lumot affillanganlikni deyarli ko'rmaydi (5 ta real ishda 0/5) — 'faqat ochiq data' qatori shuni ko'rsatadi.
- Integratsiya bo'lsa, natija guruhlar qanchalik yaxshi yashiringaniga bog'liq: 'oson'dan 'qiyin'gacha oraliq — bitta raqam emas.
- Shu sabab joriy etish rejasida ustuvorlik: yuqoridagi jadvalda eng katta koeffitsientli manbalar birinchi ulanadi.
