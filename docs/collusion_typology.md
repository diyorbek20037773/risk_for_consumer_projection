# Til biriktirish sxemalari → bizning signallar va ma'lumot

Versiya: 2026-12-02. Sxemalar ro'yxati jamoa tomonidan tayyorlangan. ⚠ O'zbekiston misollari (YHXX muzeyi, Qarshi kanal boshqarmasi, 8 647 imtiyozli shart / 801 asossiz chetlatish) uchun manba hali `docs/sources.md` ga kiritilmagan. Ular pitch'da ishlatilishidan oldin havola bilan tasdiqlanishi shart.

Holat: ✅ hozirgi ma'lumot bilan aniqlanadi · 🟡 bayonnoma / ishtirokchilar yoki qo'shimcha ochiq ma'lumot yig'ilgandan keyin · 🔴 faqat rasmiy integratsiya bilan (hakatonda sintetik sandbox)

| # | Sxema | Aniqlash signali (feature) | Ma'lumot manbasi | Holat | Hozirgi ma'lumotdagi birinchi raqam |
|---|---|---|---|---|---|
| **A1** | Soxta taklif (cover bidding) | `cover_bid_gap` (yutqazgan g'olibdan necha % qimmat), `bid_rd` (g'olib bilan 2-o'rin orasidagi masofa va yutqazganlar orasidagi tarqalish nisbati), `bid_cv`, `loser_at_start_price`, `perennial_runner_up`, **`vat_anomaly`** (QQS kutilganidan 10/100/1000 marta farq qiladi — YHXX misolidagi "shoshib to'ldirilgan" taklif) | Bayonnoma: barcha narxlar va QQS | 🟡 | 2 ta bayonnomada bir xil "doimiy 2-o'rin" naqshi (525012, 525415) |
| **A2** | Navbat bilan yutish (bid rotation) | `rotation_index` (guruh ichida g'olibning almashishi), `win_share_entropy` (g'alabalar teng taqsimlanganmi), `group_closedness` (doim bir xil 3–5 firma) | Ishtirokchilar ro'yxati (`GetCriteriaFiles`) + bitimlar | 🟡 | — |
| **A3** | Taklifdan voz kechish (bid suppression) | `regular_bidder_absent` (doimiy ishtirokchi aynan shu lotda yo'q), `withdrawn_bid`; to'liq isbot uchun `subcontract_to_loser` | Ishtirokchilar tarixi 🟡; subpudrat / e-faktura (Soliq) 🔴 | 🟡/🔴 | — |
| **A4** | Bozorni bo'lib olish (market allocation) | `region_exclusivity` (firma faqat bitta hududda yutadi), `cross_region_participation` (boshqa firmaning "hududida" umuman qatnashmaydi) | icppa: hudud + g'olib ✅; boshqa hududlardagi qatnashish → ishtirokchilar ro'yxati 🟡 | ✅/🟡 | 10+ g'alabali 1 359 yetkazib beruvchining 42% i faqat bitta hududda yutgan. ⚠ Mahalliy firmalar uchun bu odatiy holat, qatnashish ma'lumotisiz signal emas |
| **A5** | Affillangan firmalar | `same_address`, `near_address`, `same_phone_email`, `registered_same_period` 🟡; `shared_founder`, `shared_person`, `same_ip`, `same_signer`, `same_bank_account` 🔴 | Reyestr (manzil, sana, telefon) 🟡; JSHSHR, IP, ERI, bank 🔴 | 🟡/🔴 | — |
| **A6** | Auksionda "uxlab yotgan" savdo | `auction_drop_near_zero` (narx pasayishi ≈ 0), `n_steps` (narx qadamlari soni — manbasini topish kerak) | icppa auksion: boshlang'ich va shartnoma summasi | ✅ | Shartnoma tuzilgan 20 904 auksionning **7,3%** ida narx deyarli tushmagan (≤ 0,5%). Auksionlar bo'yicha mediana pasayish 28% |
| **A7** | Bir xil hujjatlar | `same_tech_scores`, `submit_time_gap` 🟡; fayl metama'lumoti (muallif, shablon), bir xil imlo xatolari, IP 🔴 | Bayonnoma 🟡; taklif fayllari va loglar (UZEX) 🔴 | 🟡/🔴 | 525012-lotda bitta firma ikki taklifni 5 daqiqa farq bilan yuborgan (o'zi uchun tabiiy holat) |
| **B8** | Bitta firmaga moslab yozilgan texnik topshiriq | `single_bidder_share` (buyurtmachi kesimida), `rivals_disqualified_ratio`, `filler_bidder` (doim chetlatiladigan ishtirokchi), `decided_by_subjective_score` (g'olibni ekspert bali hal qilgan) | Bitimlar ✅; bayonnoma (chetlatish sababi, ballar) 🟡; texnik topshiriq matni (NLP) — kelajakda | ✅/🟡 | Oxirgi 12 oyda yagona ishtirokchili lotlar 3,6%; 5+ lotli **17 buyurtmachida** bu ulush ≥ 30% |
| **B9** | Xaridni bo'lib yuborish | `split_purchase` (bitta buyurtmachi + bitta yetkazib beruvchi + bitta tovar kodi + qisqa davr, summa limitdan sal past) | icppa ✅, lekin **e-do'kon va to'g'ridan-to'g'ri xaridlar yig'ilmagan**; limitlar qonundan olinadi | 🟡 | Raqobatli turlarda 4 854 guruh (toraytirish kerak). To'liq aniqlash uchun e-do'kon ma'lumoti kerak (~1,3 mln) |
| **B10** | "Yaqin" firma | `customer_supplier_same_address`, `winner_share_at_customer`, `new_firm_winner` (tenderdan oldin ochilgan) 🟡; `commission_supplier_link` (qarindoshlik) 🔴 | Bitimlar ✅ + reyestr 🟡 + JSHSHR/FHDY 🔴 | ✅/🟡/🔴 | 525012-lotda buyurtmachi va g'olib manzili bir xil (A.Temur ko'chasi, 105) |
| **B11** | Qisqa muddat, yashirin e'lon | `bid_window_days` (e'lon → oxirgi muddat), `pre_holiday_announcement` (bayram arafasi), kam ishtirokchi bilan birgalikda | `GetTrade`: start_date / end_date (1 so'rov/lot) 🟡; bayramlar kalendari | 🟡 | — |

## Qamrov xulosasi
- **Hozir aniqlanadi (✅):** A6 to'liq; A4, B8, B9, B10 qisman. Asosida bitimlar va icppa jadvallari.
- **Bayonnoma va ishtirokchilar yig'ilgandan keyin (🟡):** A1, A2, A3 (qisman), A7 (qisman), B8 (to'liq), B11. **11 ta sxemadan 9 tasini** asosan shu ma'lumot ochadi → 3-qadam (bayonnomalarni yig'ish) eng muhim ish.
- **Faqat integratsiya bilan (🔴):** A5 (JSHSHR, IP, bank), A3 (subpudrat), A7 (fayllar, IP), B10 (qarindoshlik) → sintetik sandbox va joriy etish rejasi.

## Yangi ma'lumot ehtiyojlari (ro'yxat tufayli qo'shildi)
1. `GetTrade` (B11 uchun e'lon va oxirgi muddat sanalari) → bayonnoma bilan birga, 1 so'rov/lot.
2. icppa e-do'kon va to'g'ridan-to'g'ri xaridlar (B9 uchun) → faqat tanlangan buyurtmachilar bo'yicha, `organInn` filtri bilan.
3. Xarid usullari limitlari (B9) → qonun hujjatidan, `docs/sources.md` ga.
4. Bayramlar kalendari (B11).
