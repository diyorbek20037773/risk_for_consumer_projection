# EDA v1 — birinchi ma'lumot tahlili

Sana: 2026-12-02 · Skript: `scripts/eda.py` · Ma'lumot: `python -m pipeline.build` (yig'ish hali davom etmoqda, raqamlar oraliq)

## Qamrov
| Manba | Qatorlar | Davr | Izoh |
|---|---|---|---|
| etender.uzex.uz bitimlar | 51 495 (165 421 dan) | 2024-05 … 2026-12 | Oyiga ~1 200–1 800 bitim. Yig'ish davom etmoqda |
| xarid.icppa.uz | 73 571 | 2025-11 … 2026-12 | TENDER 6 145 · BEST_OFFER 50 338 · AUCTION 16 000 · SIMPLIFIED 1 088 |

## Asosiy topilmalar (etender, so'mdagi 49 874 lot)

**1. Lotlarning yarmidan ko'pida atigi 2 ishtirokchi bor.**
| Ishtirokchilar | 1 | 2 | 3 | 4 | 5 | 6+ |
|---|---|---|---|---|---|---|
| Lotlar ulushi | 1,1% | **53,5%** | 23,5% | 10,8% | 5,3% | 5,8% |

**2. Raqobat kamaygan sari narx pasayishi yo'qoladi** (raqobat egri chizig'i):
| Ishtirokchilar | 2 | 3 | 4 | 5 | 6 | 8+ |
|---|---|---|---|---|---|---|
| Narx pasayishi (mediana) | **2,0%** | 5,6% | 12,0% | 19,2% | 27,1% | 32,1% |
| Pasayish < 1% bo'lgan lotlar | **37,0%** | 22,6% | 14,3% | 9,6% | 6,8% | 3,7% |

→ 2 ishtirokchili va narx pasayishi < 1% bo'lgan lotlar: **9 856 ta**, shartnomalar summasi **6 771 mlrd so'm**. Bu ortiqcha to'lov emas, balki skrining uchun eng birinchi "hovuz".

**3. Takrorlanuvchi buyurtmachi → g'olib juftliklari bor.** Bitta juftlikda 294 tagacha g'alaba. Lekin top-10 juftlikning aksariyati davlat aktivlari agentligi uchun **baholash xizmatlari**. Bu tor, litsenziyalangan bozor bo'lishi mumkin. Xulosa: signallarni **toifa ichida** solishtirish kerak, umumiy emas.

**4. Konsentratsiya.** 10+ lotli 928 buyurtmachining 14,2% ida bitta yetkazib beruvchi lotlarning yarmidan ko'pini yutgan.

## icppa
- Narx pasayishi (mediana): auksion 32%, tender 9,8%, eng yaxshi taklif 5%, kichik qiymatli xarid 0%.
- Lotlarning 22% i bekor qilingan (CANCELLED).
- **Xaridni bo'lib-bo'lib qilish nomzodlari** (bitta buyurtmachi + bitta yetkazib beruvchi + bitta kun + bitta tovar kodi, ≥2 lot): 4 854 guruh, 14 644 lot. ⚠ Bularning bir qismi qonuniy ko'p lotli xarid bo'lishi mumkin. Keyingi qadamda faqat **bir xil tovar kodi + chegara ostidagi summa** sharti bilan toraytiriladi.

## Qarorlar
1. Bayonnoma (barcha narxlar) yig'ish uchun ustuvorlik: **2–3 ishtirokchili lotlar**. Jami 38 379 ta; oxirgi 12 oydagisi taxminan 12 ming ta (aniq son yig'ish tugagach).
2. Barcha signallar **toifa va xarid usuli ichida** normallashtiriladi.
3. Bo'lib-bo'lib qilish qoidasi aniqlashtiriladi (yuqoridagi ⚠).
