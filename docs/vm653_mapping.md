# VM-653 qarori (01.12.2026) → Risk tizimi

Manba: Vazirlar Mahkamasining 2026-yil 1-dekabrdagi 653-son qarori "Davlat xaridlarida manfaatlar to'qnashuvi, affillanganlik, raqobatga qarshi kelishuvlarni aniqlash va bartaraf etish chora-tadbirlari to'g'risida" (QMMB: 09/26/653/1162-son, 02.12.2026). Fayl: `docs/8644613.pdf` (foydalanuvchi bergan skaner nusxa; lex.uz: https://lex.uz/pdfs/-8644613 — research session, rasmiy kanal orqali; raqam skaner fayl nomi bilan bir xil). Matn skanerdan o'qildi; iqtiboslar mazmunan berilgan.

## 1. Qaror nima deydi (qisqa)
- **Ikki nizom tasdiqlandi:** (1-ilova) manfaatlar to'qnashuvi va affillanganlikni aniqlash tartibi; (2-ilova) raqobatni cheklovchi harakatlar va raqobatga qarshi kelishuvlarni aniqlash tartibi. Har birining o'z **xavf indikatorlari** ro'yxati bor.
- **4-band:** Raqamli texnologiyalar vazirligi **3 oy ichida** manfaatlar to'qnashuvi va raqobatni cheklovchi harakatlarga doir **xavf indikatorlarini aniqlash imkonini beruvchi** idoralar axborot tizimlarini maxsus axborot portaliga va elektron tizimlarga integratsiya qiladi.
- **5-band:** nazorat organlari va operatorlar **sun'iy intellekt asosida avtomatik tahlil qiluvchi modullarni ishlab chiqish va joriy etish** choralarini ko'radi. (2-nizom 24-band ham shuni takrorlaydi.)
- **3-band:** Sanoat kooperatsiyasi va davlat xaridlari agentligi 3 oyda portal va elektron tizimlarni moslashtiradi.
- **Affillanganlik** portal orqali **avtomatik** tekshiriladi (ulush, rahbarlik, yaqin qarindoshlik — FHDY arxivi, Yagona milliy mehnat tizimi, my.gov.uz tadbirkorlar moduli, Qimmatli qog'ozlar markaziy depozitariysi, benefitsiarlar ro'yxatlari). Aniqlansa, taklif qabul qilinmaydi.
- **Raqobatga qarshi kelishuvlarni** baholovchi vakolatli organ — **Raqobat qo'mitasi** (2-nizom 7-, 10-, 11-bandlar). Qo'mita ularni **avtomatlashtirilgan tahlillar** va integratsiya orqali olingan ma'lumotlardan foydalanib aniqlashi mumkin (11-band).
- **Yaqin qarindoshlar:** ota-ona, aka-uka, opa-singil, o'g'il, qiz, er-xotin, shuningdek er-xotinning ota-onasi, aka-ukasi, opa-singlisi va farzandlari.

**Pitch uchun ma'nosi:** davlat 01.12.2026 da aynan Risk qiladigan ishni — xavf indikatorlari bo'yicha AI asosida avtomatik tahlilni — majburiy vazifa qilib qo'ydi. Risk shu qarorni amalda bajaruvchi tayyor prototip.

## 2. Bo'linish: portal nimani qiladi, Risk nimani qo'shadi
| | Portal (qaror bo'yicha) | Risk |
|---|---|---|
| Affillanganlik (ulush, rahbar, qarindosh) | Avtomatik, yopiq reyestrlar bilan | Integratsiya ulagichi; ochiq ma'lumotda bilvosita belgilar (bir manzil, bir vaqtda ochilgan, doim birga qatnashish) |
| **Kelishuv xatti-harakati** (soxta taklif, navbat, voz kechish, narx naqshi) | Qarorda indikator sifatida sanalgan, lekin aniqlash usuli berilmagan | **Asosiy kuchimiz:** bayonnomalar, tarix, tarmoq, AI tekshiruv navbati |

## 3. 2-nizom ilovasi — 25 ta xavf indikatori va Risk
Holat: ✅ hozir ishlaydi · 🟡 qisman / ma'lumot qo'shilsa · 🔴 faqat integratsiya · ❌ qamrab olinmagan

| № | Indikator (mazmunan) | Risk'dagi signal | Holat |
|---|---|---|---|
| 1 | Hujjatlarda aniq ishlab chiqaruvchini ko'rsatish | Tovar qatorlari nomida brend/model — matn tahlili | 🟡 |
| 2 | Tovar ko'rsatkichlarini bitta ishlab chiqaruvchiga moslash | Texnik topshiriq matni (NLP) | 🔴 hujjat kerak |
| 3 | Asossiz, raqobatni cheklovchi talablar | Malaka talablari (896 ta buyurtmachi qo'shgan nostandart blok) — qo'shimcha tahlil mumkin | 🟡 |
| 4 | Noto'g'ri ma'lumot tarqatish / ma'lumotni cheklash | — | ❌ |
| 5 | Takliflarni hujjatlarga zid baholash, asossiz chetlatish | `subjective_decides`, chetlatilganlar ulushi, texnik ballar farqi (PU) | ✅ |
| 6 | Hujjatlarni qabul qilishni asossiz rad etish | Chetlatish sabablari (bayonnoma) | 🟡 |
| 7 | Ishtirokchilar sonini asossiz cheklash | `low_comp_no_drop`, yagona ishtirokchi | ✅ |
| 8 | Manfaatlar to'qnashuvi, affillanganlik | `commission_concentration`, `captive_customer`, bir manzil; JSHSHR | ✅/🔴 |
| 9 | **Boshqa ishtirokchining g'olib bo'lishi uchun shart-sharoit yaratish maqsadida taklif berish** | `cover_pair`, `decorative_bidder`, `perennial_runner_up` — aynan soxta taklif | ✅ |
| 10 | Raqobatli usul o'rniga to'g'ridan-to'g'ri shartnoma | icppa DIRECT turi (yig'ilmagan) | 🟡 |
| 11 | Soxtalashtirilgan taklif, avtomatik baholashga noto'g'ri ma'lumot | `vat_anomaly` (zaif) | 🟡 |
| 12 | Bir necha tovarni bitta lot/ofertaga joylash | Tovar qatorlari soni; e-do'kon yig'ilmagan | 🟡 |
| 13 | Tovar tasnifi nomiga mos emas | Tovar nomi ↔ klassifikator kodi | 🟡 |
| 14 | Mahalliy ishlab chiqaruvchi sahifasida boshqa ishtirokchi | `local_producer` maydoni bor, tekshirilmagan | 🟡 |
| 15 | Insofsizlar reyestridagi ishtirokchi | Malaka tekshiruvi (`qual_unscrupulous`) | ✅ |
| 16 | Soliq qarzi, sud qarori bo'yicha bajarilmagan majburiyat | `qual_tax_debt`, `qual_mib_debt` | ✅ |
| 17 | To'lovga qobiliyatsizlik (bankrotlik) | `qual_bankruptcy` | ✅ |
| 18 | Litsenziya/sertifikatsiz ishtirokchi | Chetlatish sabablari matnida | 🟡 |
| 19 | Mablag'dan ortiq xarid | Byudjet ma'lumoti yo'q | ❌ |
| 20 | Ishtirokchilarning bir-biridan subsidiya/moliyaviy yordam olgani | E-faktura (Soliq) | 🔴 |
| 21 | **Turli manzildagi ishtirokchilar bitta manzil yoki bitta IP'dan hujjat topshirgan** | `same_address` (reyestr, hisoblanmoqda); IP — UZEX | 🟡/🔴 |
| 22 | **Affillanmagan ishtirokchilarning takliflari bitta shaxs tomonidan berilgan** | ERI imzolovchisi — UZEX; vaqt yaqinligi (`fast_submissions`, zaif) | 🔴 |
| 23 | **Buyurtmachi va ishtirokchi(lar)ning yuridik manzili, telefoni, emaili bir xil** | Reyestr manzili + buyurtmachi manzili (`GetTrade`) | 🟡 |
| 24 | Taklif hujjatlarini tayyorlashdagi bir xillik | Bir xil texnik ballar / jami narx; hujjatlar — UZEX | 🟡/🔴 |
| 25 | **G'olib taklif akseptini asossiz amalga oshirmaslik / shartnomadan asossiz bosh tortish** | **Rad etish → zaxira g'olib zanjirlari** (2 211 lot, 158 takroriy juftlik) | ✅ |

**Qamrov:** 25 dan **8 tasi ✅**, **12 tasi 🟡** (ma'lumot qo'shilsa), **3 tasi 🔴**, **2 tasi ❌**.

## 4. 2-nizom 17-band "d" — kelishuv alomatlarini tekshirish
Qaror kelishuv alomati sifatida quyidagilarni alohida sanaydi (Risk'dagi mos signal qavsda):
- ishtirokchilarning turli manzilda ro'yxatdan o'tgan holda bitta manzil yoki bitta IP'dan foydalanishi (`same_address`; IP 🔴);
- o'zaro bog'liq bo'lmagan ishtirokchilar takliflarini bitta shaxs berishi (🔴);
- buyurtmachi va ishtirokchilarning yuridik manzili, telefoni, emaili bir xilligi (🟡);
- taklif hujjatlaridagi bir xillik (🟡);
- **bitta ishtirokchining avvalgi savdolardagi ishtiroki, g'oliblarning hududlar, sohalar, buyurtmachilar kesimidagi ketma-ketligi, takliflarning narx va sifat bo'yicha o'zgarishi, baholash natijalari** — bu aynan Risk'ning INN tarixi, navbat/bozorni bo'lish tahlili, narx skrininglari va tarmoq tahlili (✅).

## 5. Ta'sir: nimani o'zgartiramiz
1. **Signal matnlari va PDF:** har bir signal yoniga qaror indikatori raqamini qo'shish ("VM-653, 2-ilova, 9-indikator"). Inspektor va komissiya qaysi rasmiy belgiga mos kelishini ko'radi.
2. **Pitch:** "01.12.2026 dagi 653-son qaror AI asosida avtomatik tahlilni majburiy qildi (5-band) va 3 oy muddat berdi (3-, 4-bandlar). Risk — shu talabni bugun bajaruvchi prototip."
3. **Joriy etish rejasi:** integratsiya bosqichi qarorning 4-bandi (idoralar tizimlarini portalga integratsiya) bilan bog'lanadi; affillanganlik qismi portalning o'z avtomatik tekshiruvi bilan to'ldiriladi.
4. **Ustuvor yangi signallar** (qaror ro'yxatida bor, bizda ma'lumot qisman bor): №23 (buyurtmachi va ishtirokchi manzili bir xil), №1 (tovar nomida brend), №3 (nostandart malaka talablari), №14 (mahalliy ishlab chiqaruvchi belgisi).
