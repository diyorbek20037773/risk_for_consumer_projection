# Risk — Risk-menejment tizimi (svetofor) va komissiya uchun risk xulosasi

Versiya: 2026-12-02 · Holat: **taklif.** Jamoa tasdiqlagan: chiqish 2 daraja (qizil/yashil). Chegaralar va ulushlar tasdiqlanmagan — ular model metrikalaridan olinadi · Manbalar: `docs/sources.md` (#5–#12)

---

## 1. Xorijiy tajriba: kim, nima qilgan, biz nimani olamiz

| Davlat / tizim | Nima qiladi | Natija (rasmiy manba bo'yicha) | Biz uchun saboq |
|---|---|---|---|
| **Janubiy Koreya — BRIAS** (KFTC, 2006-yildan) | Elektron xarid tizimidan (KONEPS) savdo ma'lumotini avtomatik oladi, har bir til biriktirish ko'rsatkichi bo'yicha ball hisoblaydi; yuqori ball = tergovchilar uchun yo'nalish | 8 yilda BRIAS tahlili asosida 10 ta kartel ishi ochilgan va jarimalar qo'llangan | Xarid platformasiga **to'g'ridan-to'g'ri ulanish** kerak. Ball isbot emas, faqat yo'nalish beradi |
| **Braziliya — ALICE** (CGU, 2014-yildan) | Har kuni e'lonlar va xarid jarayonlarini tahlil qiladi: 37 ta avtomatik audit yo'nalishi, 46 ta davlat bazasi bilan solishtirish. Alert **xarid hali tugamasdan** buyurtmachiga va 500+ auditorga boradi. Compras.gov.br ga integratsiya qilinmoqda | 2024-yilda 118 069 ta jarayon tahlil qilingan; alertlardan keyin e'lonlarga kiritilgan o'zgarishlar R$ 257 mln tejagan (CGU ma'lumoti) | **Bizning modelimizga eng yaqin:** ikki kanal — buyurtmachi (oldindan ogohlantirish) va nazorat organi (audit) |
| **Yevropa Ittifoqi — ARACHNE / Arachne+** (Yevropa Komissiyasi) | 100+ risk ko'rsatkichi, 7 toifa (xarid, shartnoma, konsentratsiya, obro'...). **Buyurtmachi va pudratchi o'rtasidagi shaxsiy va yuridik bog'lanishlarni** aniqlaydi | Ochiq raqam yo'q. Rasmiy qoida: "risk balli asosida avtomatik qaror qabul qilinmaydi" | Manfaatlar to'qnashuvi (B yo'nalishi) uchun shaxs ↔ kompaniya grafi. **Avtomatik qaror yo'q** |
| **Ukraina — Prozorro risk-indikatorlari** (Davlat audit xizmati, 2017–2018) | ~40 ta avtomatik indikator. Bir yoki bir nechtasi yonsa, auditor monitoring boshlash-boshlamaslikni hal qiladi, monitoring 15 ish kuni. Natijalar DOZORRO'da ochiq | Barcha tenderlarning 2% dan kamrog'i monitoringga tushadi (TI Ukraine) | **Svetofor + ish tartibi** (kim, necha kunda). Qizil zonani kichik ushlash kerak, aks holda auditorlar uddalay olmaydi |
| **Shveytsariya — COMCO skriningi** (2008-yildan) | Har bir tenderda takliflar narxi bo'yicha: variatsiya koeffitsienti (CV) va g'olib bilan 2-o'rin orasidagi nisbiy masofa (RD). Shubhali firmalar keyin chuqur tekshiriladi | See-Gaster yo'l qurilishi kartelida skrining belgilagan firmalar 2016-yilda jazolangan | Bizdagi bayonnomalarda **barcha takliflar narxi bor**, demak bu metodni to'liq qo'llay olamiz |
| **Buyuk Britaniya — CMA** | 2017-yilgi "Screening for Cartels" vositasi **muomaladan olib tashlangan**. Hozir ichki BRIT vositasi bilan pilotlar o'tkazilmoqda | CMA hujjati (2026-09): Buyuk Britaniyada **yutqazgan takliflar haqidagi ma'lumot muntazam yig'ilmaydi**, bu esa aniqlash uchun eng muhim ma'lumot | Ma'lumotsiz vosita ishlamaydi. **Bizning ustunligimiz:** O'zbekistonda yutqazganlar narxi bayonnomada e'lon qilinadi |
| **AQSh — Procurement Collusion Strike Force** (DOJ, 2019-yildan) | Mashinali o'qitish, tarmoq tahlili, xarid ma'lumotlari skriningi; xaridchilarni o'qitish | 39 000+ agent, auditor va xaridchi o'qitilgan (DOJ) | Tarmoq (graf) tahlili + **xaridchilarni o'qitish** — joriy etish rejasining bir qismi |
| **Rossiya — FAS "Bolshoy sifrovoy kot"** | Ishtirokchilarning IP manzili, email va xatti-harakat naqshlarini taqqoslaydi | Sud bir ishda FAS qarorini bekor qilgan: faqat umumiy IP va email til biriktirishni isbotlash uchun yetarli emas | **IP muhim signal, lekin yolg'iz o'zi isbot emas.** Doim bir nechta signal birga ko'rilishi kerak |

### Umumiy xulosa: 6 ta tamoyil
1. **Signal, ayblov emas.** Hech bir tizim avtomatik jazolamaydi (ARACHNE, BRIAS).
2. **Ikki kanal:** xarid komissiyasi (qarordan oldin ogohlantirish, ALICE) va nazorat organining risk bo'limi (tekshiruv, Prozorro).
3. **Bir nechta signal birga.** Yagona signal (masalan, IP) yetarli emas (FAS sud ishi).
4. **Yutqazganlar narxi — eng qimmatli ma'lumot** (CMA, COMCO). Bizda u bor.
5. **Qizil zona kichik va boshqariladigan bo'lsin**, aniq ish tartibi va muddat bilan (Prozorro: 15 ish kuni).
6. **Natijani o'lchash va qayta aloqa:** tekshiruv natijasi modelga qaytadi (yangi labellar), tejalgan summa hisoblanadi (ALICE).

---

## 2. Natija: ikki daraja — qizil / yashil

**Qaror (2026-12-02, jamoa):** chiqish 3 emas, **2 daraja**: 🔴 qizil yoki 🟢 yashil. Sabab: komissiya va risk bo'limi uchun aniq "ha/yo'q" signali kerak, "sariq" esa javobgarlikni noaniq qoldiradi. Ichki 0–100 ball saqlanadi: risk bo'limi qizil ro'yxatni ball bo'yicha tartiblaydi, lot kartochkasi esa chegaraga yaqin yashil lotlar uchun ham sababni ko'rsatadi.

Ball 0–100. Ikki xil qoida birga ishlaydi:
- **Umumiy ball:** barcha signallarning og'irlikli yig'indisi (model).
- **"Qattiq" signallar:** yonsa, ball qanday bo'lishidan qat'i nazar **qizil** beriladi.

| Daraja | Shart | Kimga | Tavsiya etilgan harakat | Muddat |
|---|---|---|---|---|
| 🟢 **Yashil** | ball beruvchi indikatorlar < 2 yoki kunlik navbatga sig'magan | Komissiya (hisobotda) | Odatdagi tartibda davom etish | — |
| 🔴 **Qizil** | kamida 2 ta ball beruvchi indikator (100 ballik tizim) **va** kunlik navbatga sig'gan (10 × 8) | **Risk bo'limiga darhol alert** + komissiyaga ogohlantirish | Shartnoma imzolanishidan oldin qo'shimcha tekshiruv tavsiya etiladi | Masalan, 5 ish kuni (kelishiladi) |

**Qattiq signallar:**
- `same_ip` — ikki taklif bitta IP'dan;
- `same_signer` — ikki taklifni bitta ERI egasi imzolagan;
- `shared_person` — ikki ishtirokchida bitta rahbar yoki ta'sischi (JSHSHR bo'yicha);
- `relatives_link` — ishtirokchilar rahbarlari qarindosh;
- `commission_supplier_link` — komissiya a'zosi va yetkazib beruvchi o'rtasida bog'lanish.

**Chegara oldindan belgilanmaydi.** Qizil/yashil chegarasi va qizil ulushi tanlangan modelning test to'plamidagi metrikalaridan (precision–recall) kelib chiqadi va jamoa bilan kelishiladi (`docs/model_plan.md`). Engine v1 dagi 70 va ~3% — vaqtinchalik percentile kalibrlash natijasi, real topilma emas.

---

## 3. Komissiya uchun risk xulosasi: yetkazib beruvchilarni solishtirish

### Qachon beriladi
Takliflar ochilib, baholangandan keyin, **komissiya ovoz berishidan oldin.** Hakaton demosida o'tgan bayonnomalar "ovozdan oldingi holat" sifatida ko'rsatiladi.

### Muhim huquqiy chegara
G'olib qonun va tender hujjatlarida belgilangan baholash mezonlari (narx + texnik ball) bo'yicha aniqlanadi. Bizning tizim **reytingni o'zgartirmaydi va g'olibni tayinlamaydi.** U har bir ishtirokchi bo'yicha **risk profilini yonma-yon ko'rsatadi** va **harakat tavsiya qiladi**. Yakuniy qaror komissiyaniki.

**Manfaatlar to'qnashuvi istisnosi:** agar B yo'nalishidagi signal (komissiya a'zosi ↔ yetkazib beruvchi) yonsa, tafsilotlar **faqat risk bo'limiga** boradi. Komissiyaga esa faqat "lot qo'shimcha tekshiruvga yuborildi" degan xabar ko'rinadi. Aks holda manfaatdor a'zo o'zi haqidagi signalni ko'radi.

### Tavsiya mantig'i
| Holat | Tavsiya |
|---|---|
| 1-o'rindagi ishtirokchi 🟢, lot 🟢 | "Baholash natijasini tasdiqlash mumkin. Sezilarli xavf signali yo'q." |
| 1-o'rindagi 🔴 (boshqa ishtirokchi bilan bog'langan), keyingi o'rinda 🟢 ishtirokchi bor | "1-o'rindagi ishtirokchi bo'yicha shartnomadan oldin qo'shimcha tekshiruv tavsiya etiladi. Eng past riskli muqobil: 2-o'rindagi ishtirokchi (narx farqi +X%)." Zaxira g'olib mexanizmi qo'llanilishi huquqshunoslar bilan aniqlanadi |
| Lotdagi **barcha** ishtirokchilar o'zaro bog'langan | "Haqiqiy raqobat bo'lmagan bo'lishi mumkin. Savdoni risk bo'limiga yuborish yoki qayta e'lon qilish tavsiya etiladi." |
| 🟢, lekin ball chegaraga yaqin va signallar bor | Daraja yashil qoladi; xulosada faqat "e'tibor uchun" sifatida sabablar ko'rsatiladi (harakat talab qilinmaydi) |

### Xulosa shabloni (namuna, to'qima ma'lumot bilan)

```
TENDERSCAN AI — RISK XULOSASI                          Lot № 0000000 · 02.12.2026
Buyurtmachi: [Buyurtmachi tashkilot]         Boshlang'ich narx: 11 000 000 so'm
LOT XAVF DARAJASI:  🔴 QIZIL (82/100) — tekshiruvga tavsiya etiladi

ISHTIROKCHILARNI SOLISHTIRISH
O'rin  Ishtirokchi       Narx (so'm)   Tex.ball  Yakuniy  Risk         Asosiy signallar
1      "Alfa" MCHJ       9 642 857     59,5      89,5     🔴 85        B bilan 14 lotda birga; har safar Alfa yutgan;
                                                                       takliflar 6 daqiqa farq bilan yuborilgan
2      "Beta" MCHJ       10 800 000    58,8      85,6     🔴 80        Alfa bilan bitta yuridik manzil;
                                                                       doim Alfadan 9–12% qimmat
3      "Gamma" MCHJ      —             —         o'tmagan 🟢 15        Malakadan o'tmagan (litsenziya yo'q)

NEGA SHUBHALI (top-3)
 1. Alfa va Beta oxirgi 12 oyda 14 ta savdoda birga qatnashgan va har safar Alfa yutgan.
 2. Beta narxi doim g'olibdan 9–12% qimmat ("qoplovchi taklif" naqshi, OECD).
 3. Ikkala taklif 6 daqiqa farq bilan yuborilgan; yuridik manzillari bir xil.

TAVSIYA
 • Shartnoma imzolanishidan oldin qo'shimcha tekshiruv tavsiya etiladi (risk bo'limiga alert yuborildi).
 • Lotda raqobat deyarli yo'q: 3-ishtirokchi malakadan o'tmagan, qolgan ikkitasi o'zaro bog'langan.

Ushbu natija avtomatik skrining asosida olingan xavf signali bo'lib, qonunbuzarlik faktini tasdiqlamaydi.
Yakuniy xulosa vakolatli organ tomonidan chiqariladi. Manba: etender.uzex.uz, xarid.icppa.uz
```

---

## 4. Risk bo'limi uchun alert
- **Kanal:** tizim ichidagi "Alertlar" sahifasi + email yoki Telegram bot (qaysi biri — qo'mita bilan kelishiladi).
- **Tarkibi:** lot, daraja, top-3 signal, bog'lanishlar grafi havolasi, PDF xulosa.
- **Ish tartibi:** alert → mas'ul xodim biriktiriladi → holat: *ko'rib chiqilmoqda / asossiz / tekshiruvga yuborildi / tasdiqlandi*. Har bir harakat audit jurnaliga yoziladi.
- **Qayta aloqa:** "tasdiqlandi" va "asossiz" holatlari modelni qayta o'qitish uchun label bo'ladi (6-tamoyil).
