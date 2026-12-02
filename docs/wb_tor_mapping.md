# Jahon banki texnik topshirig'i → Risk funksiyalari

Manba: https://gov.uz/en/imv/news/view/113580 — "Developing Software based on AI Solutions to Detect Bid-Rigging in Public Procurement Procedures" (IDA 6431-UZ, Ref. AMC-AIPROCURE-CQS; mijoz: Raqobat qo'mitasi). E'lon qilingan: 2025-12-23. Matn research sessiyasi tomonidan so'zma-so'z ko'chirilgan; bizning sessiya sahifani o'zi ochib tekshirmagan.

Hakaton saytining nomi (hackaton.fairtech.uz) ToR'dagi "Fair Tech" portali bilan bir xil. Hakamlar shu talablarni ko'z oldiga keltirib baholashi ehtimoli bor.

## Minimal funksiyalar (ToR so'zma-so'z) va bizdagi holat
| # | ToR talabi | Risk'da | Holat |
|---|---|---|---|
| 1 | "detection of abnormal price deviations between bids" | Bayonnoma narxlari: yutqazgan narxi / boshlang'ich narx, 1- va 2-o'rin farqi, CV, RD, bir xil narxlar | 🟡 bayonnomalar yig'ilmoqda, parser tayyor |
| 2 | "identification of repeated use of identical contact details, IP addresses, or email domains by different participants" | Yopiq ma'lumot: integratsiya ulagichi + sintetik sandbox. Ochiq qismi: reyestrdagi manzil va telefon | 🔴 integratsiya |
| 3 | "recognition of coordinated participation patterns among companies across multiple tenders" | Birga qatnashish grafi, "doim 2-o'rin" juftliklari, **refusal → zaxira g'olib zanjirlari** (`ml/refusal_chains.py`) | 🟡 computed offline, not yet scored (zanjirlar oflayn hisoblangan, ballga va lot kartochkasiga hali kirmagan; tarmoq grafida faqat qirra sifatida) |
| 4 | "detection of suspicious timing anomalies (e.g., bids submitted within identical short intervals)" | Bayonnomadagi taklif yuborilgan vaqt: takliflar orasidagi minimal daqiqa | 🟡 bayonnomalardan |
| 5 | "generation of automatic alerts and analytical reports for the Committee staff" | Qizil lot → risk bo'limiga alert, komissiya uchun PDF xulosa | 🟡 dashboard / API qurilmoqda |

## Nofunksional talablar (ToR so'zma-so'z)
| Talab | Bizdagi javob |
|---|---|
| "analysis of at least 10,000 bid submissions within 5 minutes" | O'lchanadi: scoring vaqti `docs/benchmark.md` ga yoziladi |
| "minimum of 90% precision and 85% recall in pilot testing" | Biz o'z metrikalarimizni halol hisobot qilamiz: test to'plami, real labellar, qaysi ma'lumotda o'lchangani. Pilot testda (qo'mitaning tasdiqlangan ishlari bilan) shu darajaga qanday yetish rejasi |
| "ability to handle a tenfold increase in data volume" | DuckDB + Parquet, ustunli saqlash; arxitektura hujjatida |
| "Uzbek (state language) and Russian must be fully supported" | Hozir UI o'zbekcha. Ruscha — i18n tayyor, tarjima qo'shiladi |
| "explainability features so that results are understandable to non-technical Committee staff" | Har bir lot uchun o'zbekcha 3 ta sabab (SHAP / qoida) |
| "The final decision is made by a human." | "Tekshiruvga tavsiya etiladi", tizim ayblamaydi va g'olibni tayinlamaydi |
| Ma'lumot O'zbekistonda saqlanadi, "On Personal Data" qonuniga muvofiq | Docker orqali mahalliy serverga o'rnatiladi; YTT niqoblash; komissiya ismlari ko'rsatilmaydi |
| Dashboard filtrlari "by region, sector, contract value" | Lotlar ro'yxatida qo'shiladi (hudud va tovar toifasi icppa'dan) |
| Metrikalar: "precision, recall, false-positive rate" | `docs/benchmark.md` da aynan shu uchtasi hisobot qilinadi |

## ToR'dagi naqshlar
"bid rotation, identical bids, market allocation, unusual bid timing, and price clustering" — barchasi `docs/collusion_typology.md` da bor (A1, A2, A4, A7 va narx klasterlash).
