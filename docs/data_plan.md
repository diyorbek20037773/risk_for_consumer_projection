# TenderScan AI — Ma'lumot rejasi (Data Plan)

Versiya: 2026-12-02 · Jamoa: NeoTech · Holat belgilari: ✅ tekshirildi (so'rov yuborib ko'rildi) · 🟡 ochiq, lekin hali tekshirilmagan · 🔴 yopiq, faqat rasmiy integratsiya orqali

> Tizim **ayblamaydi** — u **xavf signali** beradi va "tekshiruvga tavsiya etiladi" deydi.
> Shaxsga doir ma'lumotlar (JSHSHR, qarindoshlik, IP, telefon) biz tomondan **yig'ilmaydi**; ular uchun tizimda tayyor ulagich bo'ladi, hakatonda esa **to'qima (sintetik) sandbox** ishlatiladi.

---

## 1. Maqsad: nimani aniqlaymiz

| Yo'nalish | Savol | Kim oladi |
|---|---|---|
| **A. Ishtirokchi ↔ ishtirokchi** (kartel, til biriktirish) | Bu lotdagi ishtirokchilar haqiqatan raqobatlashyaptimi yoki kelishib olganmi? | Xarid komissiyasi (ovozdan oldin), nazorat organining risk bo'limi |
| **B. Buyurtmachi ↔ yetkazib beruvchi** (manfaatlar to'qnashuvi) | Komissiya a'zosi yoki buyurtmachi g'olib bilan bog'liqmi? | Nazorat organining risk bo'limi (komissiyaga emas — manfaat egasi o'zi bo'lishi mumkin) |

Natija: (1) har bir lot uchun **risk hisoboti**, (2) kompaniya (INN) / buyurtmachi / shaxs (JSHSHR) **risk profili**, (3) chegaradan oshganda risk bo'limiga **alert** + audit jurnali.

---

## 2. Ulash kalitlari (hamma narsa shularga bog'lanadi)

| Obyekt | Kalit | Qayerdan keladi |
|---|---|---|
| Kompaniya (MCHJ, AJ, DUK...) | **INN (STIR)**, 9 raqam | etender, icppa, reyestr |
| YTT va jismoniy shaxs | **JSHSHR (PINFL)**, 14 raqam | 🔴 IIV / Soliq / ERI sertifikati |
| Lot | `trade_id` (etender), `lotId` (icppa) | etender, icppa |
| Taklif (bid) | `bid_id` | etender `GetCriteriaFiles` |
| Manzil | normallashtirilgan manzil + geokoordinata | reyestr, etender `GetTrade` |

Muammo: etender ishtirokchilar ro'yxatida **INN yo'q, faqat nom**. Yechim: nom → INN lug'ati (g'oliblar ro'yxatidagi `provider_name ↔ provider_inn`, bayonnomadagi zaxira g'olib INN'i, reyestr qidiruvi).

---

## 3. 1-qatlam: OCHIQ manbalar (hakatonda real ishlatamiz)

### 3.1 etender.uzex.uz — operator: UZEX (Tovar-xomashyo birjasi)
API host: `https://apietender.uzex.uz` · login kerak emas · to'liq tafsilot: `.claude/skills/uzex-data/SKILL.md`

| # | Endpoint | Aniq maydonlar | Hajm | Holat |
|---|---|---|---|---|
| E1 | `POST /api/common/DealsList` `{"From":1,"To":101,"System_Id":0}` | deal_id, trade_id, deal_date, start_cost, deal_cost, participants_count, customer_name, **customer_inn**, customer_type_name, provider_name, **provider_inn** (g'olib), category_name (lot nomi) | 165 421 bitim | ✅ yig'ilmoqda |
| E2 | `GET /api/common/GetTrade/{trade_id}/0` | type_name (usul), valuation_name (ball/narx), start_date, end_date, **customer_region/district/street**, delivering_phone, financing_source, budget_products (tovar kodi, miqdor, birlik narx), tech_coef/cost_coef | 1 so'rov/lot | ✅ |
| E3 | `GET /api/Common/GetCriteriaFiles/{trade_id}` | har bir taklif: **bid_id, provider_name** (barcha ishtirokchilar) | 1 so'rov/lot | ✅ |
| E4 | `POST /api/Protocol/DownloadPDF/` (asosiy bayonnoma) | **har bir ishtirokchining narxi** (QQSsiz/QQS bilan), **texnik ballar har mezon bo'yicha**, narx bali, yakuniy ball, **taklif yuborilgan sana-vaqt**, malaka natijasi va **chetlatish sababi**, soliq qarzi / bankrotlik / insofsizlar reyestri / MIB tekshiruvi natijasi, g'olib va **zaxira g'olib INN**, **komissiya a'zolari F.I.Sh. va lavozimi**, har bir a'zoning ovozi | 1 so'rov/lot (PDF, ~50 KB) | ✅ (1 ta namuna o'qildi) |

### 3.2 xarid.icppa.uz — Davlat xaridlari maxsus axborot portali
Barcha maydonchalarni yig'adi: xarid.uzex.uz, xt-xarid.uz, new.cooperation.uz, tender.mc.uz, ebirja.uz. **Manbaga havola majburiy.**

| # | Endpoint | Aniq maydonlar | Hajm (12 oy) | Holat |
|---|---|---|---|---|
| I1 | `POST /api/v1/lot/searchlots?page=&size=100` body `{purchaseType,startDate,endDate}` | lotId, organ, **organInn**, vendor, **vendorInn**, **enktCodes/enktNames** (tovar klassifikatori), startSumma, contractSumma (tiyin, taxminan), date, contractDate, platformName, purchaseType, **regionName, districtName**, contractStatus | TENDER 6 148 · BEST_OFFER 50 356 · SIMPLIFIED 1 098 · AUCTION 24 135 | ✅ yig'ilmoqda |
| I2 | O'rtacha narx moduli (e-ma'lumotnoma) | tovar kodi bo'yicha rasmiy bozor narxi | — | 🟡 endpoint topilmagan |
| I3 | Shikoyatlar ro'yxati | 113 ta ariza va bayonnoma | 113 | 🟡 benchmark uchun |
| I4 | Reyestrlar: davlat buyurtmachilari, tadbirkorlik subyektlari | buyurtmachi pasporti (bank, yuqori tashkilot) | — | 🟡 |
| I5 | Insofsizlar reyestri, Yagona yetkazib beruvchilar | — | — | 🟡 tez orada ochiladi |

### 3.3 Kompaniyalar reyestri (ochiq ko'zgu)
Rasmiy egasi: Davlat reyestri (Statistika agentligi / Soliq qo'mitasi — aniq egasini tekshirish kerak). Ochiq ko'zgu: **orginfo.uz** (uchinchi tomon agregatori).

| # | Maydon | Holat |
|---|---|---|
| R1 | INN, to'liq nom, **ro'yxatdan o'tgan sana**, **yuridik manzil** | ✅ (202700198 bo'yicha tekshirildi) |
| R2 | **Rahbar F.I.Sh., ta'sischilar** (ismi, ulushi) | 🟡 tashkilot sahifasida bo'lishi kerak; foydalanish shartlarini tekshirish kerak |
| R3 | Kompaniya telefoni, email | 🟡 sayt qidiruvida "Telefon raqamlari" bo'limi bor |

### 3.4 Boshqa ochiq manbalar
| # | Manba | Nima uchun | Holat |
|---|---|---|---|
| O1 | raqobat.gov.uz, daryo.uz, kursiv.media | Qo'mita e'lon qilgan real holatlar → benchmark va pitch faktlari | 🟡 |
| O2 | Xorijiy belgilangan kartel datasetlari (Shveytsariya, Yaponiya, Braziliya, Italiya, AQSh — Huber & Imhof va boshq.) | Narx-skrining metrikalarini **real kartel belgisi bor** datada sinash | 🟡 manzili tekshirilmagan |
| O3 | Sud qarorlari bazasi | Kompaniyaning sud tarixi | 🟡 ochiqligi tekshirilmagan |

---

## 4. 2–3-qatlam: YOPIQ manbalar (rasmiy integratsiya; hakatonda sintetik)

Kirish yo'li: nazorat organining qonuniy vakolati + idoralararo integratsiya (Elektron hukumat integratsiya platformasi orqali — aniq nomi va tartibini qo'mita bilan aniqlash kerak).

| # | Ma'lumot | Egasi | Aniq nima kerak | Feature |
|---|---|---|---|---|
| C1 | **Taklif metama'lumoti**: IP manzil, qurilma, ERI sertifikati, kirgan vaqt | **UZEX** (etender operatori) | har bir `bid_id` uchun: IP, sertifikat seriyasi, sertifikat egasining **JSHSHR**i | `same_ip`, `same_signer` |
| C2 | Rahbar va ta'sischilar **JSHSHR** bilan, ulushlar | Soliq qo'mitasi / davlat reyestri | INN → [JSHSHR, rol, ulush %, sana] | `shared_person`, `shared_founder` |
| C3 | **Qarindoshlik** | Adliya vazirligi — FHDY organlari | JSHSHR → ota-ona, er-xotin, aka-uka/opa-singil JSHSHR | `relatives_link` |
| C4 | Komissiya a'zolari **JSHSHR** | Buyurtmachi tashkilot (xarid komissiyasi buyrug'i) / UZEX | lot → a'zolar JSHSHR | B yo'nalishining asosi |
| C5 | **Aloqa bo'lganmi** (faqat fakt, mazmun emas) | Mobil operatorlar | Ikki raqam o'rtasida e'londan keyin qo'ng'iroq/SMS **bo'lganmi: ha/yo'q, soni** | `contact_after_announcement` |
| C6 | Soliq: qarz, aylanma, xodimlar soni, **elektron hisob-fakturalar** | Soliq qo'mitasi | INN → qarz, yillik aylanma, xodimlar; INN↔INN e-faktura | `shell_company`, `subcontract_to_loser` |
| C7 | Bojxona: import deklaratsiyalari | Davlat bojxona qo'mitasi | INN → tovar kodi, bojxona qiymati | `import_price_gap` |
| C8 | MIB qarzlari, sud ishlari | Majburiy ijro byurosi, sudlar | INN/JSHSHR → ochiq qarz, ishlar | `enforcement_debt` |

**C5 bo'yicha muhim:** suhbat mazmuni bizga kerak emas, faqat "aloqa bo'lganmi" degan bitta feature. Lekin hatto bu metama'lumot ham qonunga ko'ra odatda faqat huquqni muhofaza qiluvchi organlarga, sud ruxsati bilan beriladi. Shuning uchun C5 pitch'da "qonuniy asos bo'lsa ulanadigan ixtiyoriy modul" deb ko'rsatiladi. Uning **qonuniy o'rnini bosuvchilari**: C1 (bitta IP, bitta ERI imzolovchi), R3 (bitta telefon yoki email), taklif vaqtining yaqinligi (E4).

---

## 5. Feature ro'yxati: aniq manbasi bilan

### A. Ishtirokchi ↔ ishtirokchi
| Feature | Formula / mazmuni | Manba | Qatlam |
|---|---|---|---|
| `co_bid_count`, `co_bid_jaccard` | juftlik necha lotda birga qatnashgan / umumiy lotlariga nisbati | E3 + E1 | ✅ |
| `always_same_winner` | birga qatnashganda doim bittasi yutadimi | E3 + E1 | ✅ |
| `cover_bid_gap` | yutqazgan narxi g'olibdan necha % qimmat, juftlik bo'yicha barqarorligi | E4 narxlar | ✅ |
| `price_ladder` | narxlar orasidagi qadamlar bir xilligi (10 / 9,5 / 8 / 7,5) | E4 | ✅ |
| `bid_cv`, `bid_rd`, `bid_spread` | OECD skrining: variatsiya koeffitsienti, nisbiy masofa | E4 | ✅ |
| `same_tech_scores` | ishtirokchilarning texnik ballari bir xil | E4 | ✅ |
| `submit_time_gap_min` | takliflar necha daqiqa farq bilan yuborilgan | E4 | ✅ |
| `rotation_index`, `market_split` | g'oliblarning navbatma-navbat almashishi, hududlarni bo'lib olish | E1 + E2 / I1 | ✅ |
| `same_address`, `near_address` | bitta yoki qo'shni yuridik manzil | R1 | ✅ |
| `registered_same_period` | bir oy ichida ro'yxatdan o'tgan | R1 | ✅ |
| `same_phone_email` | bitta telefon yoki email | R3 | 🟡 |
| `shared_director_name` | rahbar F.I.Sh. bir xil (zaif signal) | R2 | 🟡 |
| **`same_ip`** | bir lotda ikki taklif bitta IP'dan | C1 | 🔴 sintetik |
| `same_signer` | ikki taklifni bitta JSHSHR imzolagan | C1 | 🔴 sintetik |
| `shared_person` / `shared_founder` | bitta JSHSHR ikki kompaniyada rahbar yoki ta'sischi | C2 | 🔴 sintetik |
| `relatives_link` | rahbarlar yoki ta'sischilar qarindosh | C3 | 🔴 sintetik |
| **`contact_after_announcement`** | e'londan keyin ikki ishtirokchi aloqada bo'lganmi (ha/yo'q) | C5 | 🔴 sintetik, ixtiyoriy |
| `subcontract_to_loser` | g'olib keyin yutqazganga e-faktura yozgan (kartel "ulushi") | C6 | 🔴 sintetik |

### B. Buyurtmachi ↔ yetkazib beruvchi
| Feature | Mazmuni | Manba | Qatlam |
|---|---|---|---|
| `customer_supplier_same_address` | buyurtmachi va g'olib bitta yoki qo'shni manzilda | E2 + R1 | ✅ (525012-lotda real holat topildi) |
| `winner_share_at_customer`, `customer_hhi` | bitta yetkazib beruvchi shu buyurtmachida qancha ulush oladi | E1 / I1 | ✅ |
| `rivals_disqualified_ratio` | raqiblar malakadan o'tmay qolish ulushi (talablar "moslab yozilgan"mi) | E4 | ✅ |
| `price_drop` | (boshlang'ich − shartnoma) / boshlang'ich ≈ 0 | E1 / I1 | ✅ |
| `single_bidder` | yagona ishtirokchi | E1 | ✅ |
| `split_purchase` | bir kunda, bitta juftlik, bir xil kichik summalar | I1 | ✅ |
| `overprice_vs_market` | shartnoma narxi rasmiy bozor narxidan baland | I1 + I2 | 🟡 |
| `commission_name_match` | komissiya a'zosi F.I.Sh. = g'olib rahbari F.I.Sh. (zaif) | E4 + R2 | 🟡 |
| `commission_supplier_link` | komissiya a'zosi JSHSHR = g'olib rahbari/ta'sischisi yoki qarindoshi | C4 + C2 + C3 | 🔴 sintetik |

---

## 6. Hakatonda qanday ko'rsatamiz

| Qism | Ma'lumot | Izoh |
|---|---|---|
| Asosiy skrining, graf, risk ball, benchmark | **Real** (E1–E4, I1, R1) | Real kompaniyalar, faqat "tekshiruvga tavsiya" |
| Yopiq signallar (IP, JSHSHR, qarindoshlik, aloqa, e-faktura) | **Sintetik sandbox** | **To'liq to'qima kompaniyalar va shaxslar.** Real INN'larga soxta bog'lanish *qo'shilmaydi* |
| Benchmark | Real ma'lumotga sintetik kartel qo'shish + xorijiy belgilangan datasetlar (O2) | precision@k, recall |

---

## 7. Yig'ish rejasi va holati

| Qadam | Nima | So'rovlar / vaqt | Holat |
|---|---|---|---|
| 1 | E1: etender bitimlar ro'yxati (to'liq) | ~1 655 so'rov, ~50 daq | ▶ ishlamoqda (`python -m scraper.etender deals`) |
| 1 | I1: icppa, 4 xarid turi, 2025-12-01…2026-12-01 | ~820 so'rov, ~30 daq | ▶ ishlamoqda (`python -m scraper.icppa lots`) |
| 2 | EDA: 2+ ishtirokchili lotlar, buyurtmachi/toifa kesimi | — | kutilmoqda |
| 3 | E3 + E4: tanlangan 3–5 ming lot uchun ishtirokchilar + bayonnoma → PDF parser | 2 so'rov/lot, ~3–4 soat | kutilmoqda |
| 3 | R1: g'olib va ishtirokchilarning manzili va sanasi | 1 so'rov/INN | foydalanish shartlari tekshiriladi |
| 4 | Feature jadvali → model tanlash (qoidalar + anomaly + graf; belgilangan datada supervised) | — | kutilmoqda |

Skreyping qoidalari: faqat ochiq sahifalar, 1–2 s pauza, bitta manbaga 1 ta oqim, User-Agent'da jamoa nomi, hamma javob `data/raw/` da keshlanadi.

---

## 8. Ochiq savollar (qo'mita yoki mentorga)
1. Qo'mita C1–C8 bo'yicha qaysi ma'lumotga qonuniy kirish huquqiga ega? Ulushlar bo'yicha avtomatika hozir qaysi bazadan ishlaydi?
2. Komissiya a'zolarining JSHSHR ro'yxati qayerda saqlanadi: UZEX'da yoki buyurtmachida?
3. UZEX taklif metama'lumotini (IP, ERI) qo'mitaga bera oladimi?
4. Alert kimga borishi kerak: qo'mitaning qaysi bo'limiga? Qaysi formatda (tizim ichida, email, Telegram)?
