# Risk — oraliq nazorat uchun nutq matni

> Taxminiy davomiyligi: **4–5 daqiqa** (+ savol-javob)
> Til: O'zbek · Jamoa: **NeoTech**
> Ekranda: `http://localhost:8080/holat` (Loyiha holati / MVP), keyin jonli demo.
> Qoida: hech qachon "qonunbuzarlik aniqlandi" yoki "kartel" demaymiz — faqat "**tekshiruvga tavsiya etiladi**". Firma nomlari ko'rsatilishidan oldin niqoblashni yoqamiz.

---

## 1. Kirish (≈ 20 sek)

Assalomu alaykum, hurmatli hakamlar! Biz — **NeoTech** jamoasi, loyihamiz — **Risk**. Bu davlat xaridlarida til biriktirish va affillanganlik signallarini **shartnoma imzolanmasdan oldin** topadigan, har bir qarorini tushuntiradigan AI-skrining tizimi.

## 2. Muammo (≈ 40 sek)

- 2025-yilda Raqobat qo'mitasi 16 135 ta xaridda 28 304 ta raqobatga zid harakat topdi. Lekin ular asosan **shikoyatdan keyin**, shartnoma imzolanib, pul to'langandan keyin aniqlanadi.
- Qo'mitaning risk bo'limida 9–10 xodim bor, xaridlar esa minglab. Hamma lotni qo'lda tekshirib bo'lmaydi.
- 1-dekabrdagi Vazirlar Mahkamasining 653-son qarori aynan **AI asosida avtomatik tahlil modullarini** va 3 oy ichida idoralar tizimlarini integratsiya qilishni talab qildi.

## 3. Yechim va MVP (≈ 60 sek) — `/holat` sahifasi

- **Ma'lumot:** 91 494 ta etender bitimi, 1 065 ta bayonnoma (har bir taklif narxi, ballar, yuborilgan vaqt), 81 698 ta portal loti, 1 649 ta firma reyestri — hammasi ochiq manbalardan, pauza va kesh bilan yig'ilgan.
- **EDA:** lotlarning 55 foizida atigi 2 ishtirokchi bor va u yerda narx bor-yo'g'i ~1,6% tushadi; 8 va undan ko'p ishtirokchida ~27%. Kam raqobat — davlat deyarli boshlang'ich narxni to'laydi.
- **Feature engineering:** 23 ta xavf indikatori — kam raqobat, g'olib chegirma bermaydi, soxta taklif juftligi, rad etish halqasi, komissiya konsentratsiyasi va boshqalar. Hammasi **faqat oldingi kunlar** ma'lumotidan — kelajakka qaramaymiz.
- **100 ballik tizim:** har bir indikatorning balli ma'lumotdan olingan og'irlikka proporsional — placebo testi, qatlamli statistik bog'liqlik, tashqi benchmark. Qo'lda qo'yilgan raqam yo'q.
- **Qizil qoida:** boshlang'ich narx **500 mln so'mdan katta** (lotlarning 20 foizi, lekin pulning 88 foizi), **kamida 2 ta indikator** (bitta belgi hech qachon yetarli emas) va qo'mitaning kunlik sig'imiga sig'adi (10 inspektor × 8 lot). Natija: 88 945 lotdan **569** tasi tekshiruvga tavsiya, ulardan **27** tasi hali shartnoma imzolanmagan.

## 4. Model va metrikalar — halol (≈ 60 sek)

- O'zbekistonda ochiq label yo'q. Shuning uchun 5 ta ML modelni (LogReg, Random Forest, LightGBM, XGBoost, CatBoost) **sud tasdiqlagan chet el kartellarida** o'qitdik va guruhlangan kesishma tekshiruvdan o'tkazdik.
- Bir davlat ichida ML kuchli: **PR-AUC 0,74** (tasodifiy 0,41). Lekin boshqa davlatda testda oddiy narx qoidasi eng yaxshi ML'dan yuqori (0,59 > 0,55). Xulosa: ML'ni ko'r-ko'rona ko'chirmaymiz — O'zbekistonda tushuntiriladigan indikatorlar ishlaydi. IsolationForest tasodifiy darajada chiqdi — olib tashladik.
- **PU learning** (CatBoost) faqat "**kimni birinchi tekshirish kerak**" tartibini beradi, "kim aybdor"ni emas.
- **Real ishlarda tekshiruv:** jurnalistlar fosh qilgan 115 ta lotni oldik — hozirgi model ularning faqat 3 tasini qizil qiladi. Sabab: ular affillanganlik — bir manzil, bir ta'sischi, bir telefon. Bu savdo ma'lumotida yo'q.
- Shuning uchun ochiq reyestrdan g'olib va zaxira g'olib bog'lanishini sinadik: real ishlarning **21 foizida** bog'lanish bor, oddiy lotlarda — **1 foiz**. Bu 20 baravar farq — keyingi bosqichdagi asosiy indikator.

## 5. Jonli demo (≈ 60 sek)

1. **Nazorat** — bugungi navbat: inspektor kuniga 8 ta lot, eng yuqori ball tepada.
2. **Lot kartochkasi** — Xavf balli 33/100: har bir indikator ball bilan, oddiy tilda sabab, "nimani tekshirish kerak" va VM-653 bandi.
3. **Guruh** — rad etish → zaxira g'olib halqasi: firmalar lotni bir-biriga o'tkazib turadi.
4. **PDF hisobot** qo'mitaga; **komissiya kabineti** — faqat ishtirokchilar o'rtasidagi signallar, umumiy ball ko'rinmaydi.

## 6. Maxfiylik va XAI (≈ 20 sek)

Faqat ochiq ma'lumot. Yakka tadbirkorlar niqoblanadi, komissiya a'zolari ismlari ko'rsatilmaydi. Har bir ball sabablarga bo'linadi — "qora quti" yo'q. Qarorni har doim inson qiladi.

## 7. Keyingi qadamlar (≈ 30 sek)

1. Ochiq reyestr grafini modelga qo'shish (g'olib ↔ zaxira: ta'sischi, rahbar, manzil, telefon).
2. VM-653 4-bandi bo'yicha **minimal 4 ta integratsiya**: UZEX loglari (IP, ERI), qo'mita ishlari va portal rad etish jurnali, Adliya reyestri tarixi, soliq e-faktura grafi. Sintetik ssenariyda bu aniqlikni sezilarli oshiradi — bu taxmin, real raqam pilotda o'lchanadi.
3. Bitta hududda pilot: qo'mitaning tasdiqlangan ishlari bilan real precision va recall.

Rahmat! Savollaringizga tayyormiz.

---

## Tez-tez beriladigan savollar (qisqa javoblar)

- **Aniqlik qancha?** Chet el real kartellarida PR-AUC 0,74. O'zbekistonda real ishlarda hozir past — buni ochiq aytamiz; reyestr bog'lanishi 21% / 1% natija berdi; real aniqlik pilotda o'lchanadi.
- **Nega 500 mln?** Inspektor sig'imi cheklangan: 500 mln dan katta lotlar soni 20%, lekin pul 88%. Sig'im eng katta xavf bor joyga sarflanadi. Chegara sozlamada o'zgartiriladi.
- **Nega ML emas, qoidalar?** Boshqa davlatda testda oddiy qoida ML'dan yaxshi chiqdi; qoidalar tushuntiriladi va qonunga bog'lanadi (VM-653 indikatorlari).
- **Sintetik raqamlar haqiqiymi?** Yo'q — ular "integratsiya bo'lsa nima bo'ladi" ssenariysi, ekranda doim "SINTETIK" deb yozilgan.
- **Shaxsiy ma'lumot?** Faqat ochiq; YTT niqoblanadi; ma'lumot O'zbekistonda qoladi; har bir harakat jurnalga yoziladi.
