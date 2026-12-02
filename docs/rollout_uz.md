# Risk — Davlat va biznes tizimlariga joriy etish rejasi

Versiya: 2026-12-02 · Jamoa NeoTech · Inglizcha asl nusxa: `docs/rollout.md` · Arxitektura: `docs/architecture.md`

> Risk **xavf signali** beradi va "tekshiruvga tavsiya etiladi" deydi. U qonunbuzarlikni aniqlamaydi, takliflar reytingini o'zgartirmaydi va g'olibni tayinlamaydi. **Yakuniy qarorni inson qabul qiladi.**

Quyidagi barcha raqamlar `docs/sources.md`, `docs/benchmark.md`, `docs/risk_profiles.md` yoki o'z ma'lumotimizdan (skript ko'rsatilgan) olingan. Keyingi bosqichlar muddati — qo'mita bilan kelishiladigan **taklif**, fakt emas.

## 1. Foydalanuvchi va maqsad
- **Asosiy foydalanuvchi:** Raqobatni rivojlantirish va iste'molchilar huquqlarini himoya qilish qo'mitasi — *"Davlat xaridlarida raqobatni ta'minlash va insofsiz raqobatga qarshi kurashish boshqarmasi"*. 9–10 xodim (jamoa ma'lumoti; `docs/risk_profiles.md` da mentor aytgan 8 kishi yozilgan — qo'mita bilan aniqlashtiriladi). Bugun boshqarma asosan shartnoma imzolangandan **keyin** ishlaydi.
- **Maqsad:** shartnomadan **oldin** ("до контракт") alert — g'olib aniqlangan, bayonnoma tuzilgan, shartnoma hali imzolanmagan.
- **Ikkinchi foydalanuvchi:** buyurtmachining xarid komissiyasi — faqat yetkazib beruvchi ↔ yetkazib beruvchi signallari (4-bo'lim).
- **Bu oyna ochiq ma'lumotda bor:** holati "Баённома шакллантирилган" (bayonnoma tuzilgan, shartnoma yo'q) bo'lgan 1 869 ta etender loti; ulardan 231 tasi 2026-yil 1–2 dekabrda paydo bo'lgan (`docs/risk_profiles.md` §2). Demodagi `/nazorat` navbati shu.
- **Hajm (bizning ma'lumot, oxirgi 12 oy, ish kuniga):** etender.uzex.uz tugagan tenderlar — mediana 58, 90-persentil 87; xarid.icppa.uz raqobatli xaridlar — mediana 318, 90-persentil 441 (`docs/risk_profiles.md` §2).

## 2. Boshlang'ich holat (prototip hozir nima qiladi)
| Imkoniyat | Repodagi holat |
|---|---|
| Ochiq ma'lumotni yig'ish (etender bitimlari, xarid.icppa.uz lotlari, etender bayonnomalari) | Ishlaydi, odobli va keshlanadigan skreyperlar (`scraper/`) |
| Lot xavf balli + qizil/yashil + 3 tagacha o'zbekcha sabab | Ishlaydi, **vaqtinchalik, percentile asosida kalibrlangan baseline** (`ml/engine.py`) |
| Bayonnoma screenlari P1–P8, rad etish zanjirlari, tarmoq grafi | Oflayn hisoblanadi; UI'da faqat graf bor |
| Real labelli kartel ma'lumotida benchmark | Faqat xorijiy ma'lumot (`docs/benchmark.md`) |
| Qo'mitaning shartnomagacha navbati: sig'im sozlamalari, holatlar, shoshilinch belgisi, audit jurnali | Ishlaydi (`/nazorat`, `api/review.py`) |
| Buyurtmachi komissiyasi oynasi (faqat yetkazib beruvchi ↔ yetkazib beruvchi) | Ishlaydi (`/komissiya`) |
| Niqoblash, komissiya ismlari ko'rsatilmaydi, ogohlantirishli PDF/CSV | Ishlaydi (`api/masking.py`, `scripts/make_demo_snapshot.py`) |
| Mahalliy serverga o'rnatish, oflayn | Docker Compose (`docs/runbook.md`) |

## 3. Bosqichlar

### 1-bosqich — Pilot: bitta hudud / bitta platforma (3 oy)
Qamrov: **etender.uzex.uz** (bayonnomalarida barcha takliflar narxi e'lon qilinadi — narx screenlari uchun aynan shu kerak), qo'mita tanlagan **bitta hudud**. Qo'mita serverida ishlaydi; ma'lumot O'zbekistonda qoladi.

| | |
|---|---|
| **Natijalar** | (1) Pilot hududi bo'yicha shartnomagacha lotlarni har kuni yig'ish va baholash. (2) **O'zbekiston labelli to'plami:** qo'mitaning 2025-yildagi tasdiqlangan ishlari label (ijobiy) bo'ladi, ko'rib chiqilib "asossiz" deb topilgan alertlar — salbiy. (3) Shu labellarda modelni qayta tanlash — mavjud train/test jarayoni bilan (`ml/train_benchmark.py` usuli: guruhlab bo'lish, bir nechta model va qoida baseline'lari). (4) Chegara ajratilgan pilot labellarida **precision ≥ 0.90** bo'yicha tanlanadi; **shu chegaradagi recall qanday chiqsa, shunday hisobot qilinadi**. (5) Bayonnoma screenlari (P1–P8) va rad etish zanjirlari test metrikalarini yaxshilasa, ballga qo'shiladi. (6) Xodimlarni o'qitish (texnik bo'lmagan: lot kartochkasi va tarmoqni o'qish). (7) Pilot hisoboti. |
| **KPI** | Tanlangan chegarada precision (maqsad ≥ 0.90); shu chegarada recall (hisobot qilinadi, maqsad va'da qilinmaydi); false-positive ulushi; qizil lotlarning shartnoma imzolanishidan **oldin** alert olgan ulushi; boshqarma belgilagan muddatda ko'rib chiqilgan alertlar ulushi; label sifatida qaytgan ko'rib chiqish natijalari soni. |
| **Halol boshlang'ich nuqta** | **Bugun O'zbekiston bo'yicha labelli ma'lumot yo'q.** Hozirgi barcha metrikalar xorijiy ma'lumotda o'lchangan (Yaponiya, Shveytsariya, Italiya, 7 Yevropa davlati). Hozirgi qizil ulushi (~3%) percentile kalibrlash natijasi, topilma emas (`docs/model_plan.md`). |
| **Xavflar** | Label kam va ular shikoyat orqali topilgan ishlarga og'ishgan → ko'rib chiqilgan lotlardan tasodifiy tanlanmani ham labellash. Qo'mita ishlarini lot ID bilan bog'lab bo'lmasligi mumkin → boshida ish ↔ lot moslash tartibini kelishish. Bayonnoma PDF shakli o'zgarsa parser buziladi → namunalar bo'yicha testlar; 2-bosqichda PDF o'rniga tuzilgan ma'lumot. Xodimlar sig'imi → kunlik navbat limiti (4-bo'lim). |

### 2-bosqich — UZEX va milliy xarid portali bilan integratsiya (taklif: pilotdan keyin, muddati idoralararo kelishuvlarga bog'liq)
- UZEX (etender.uzex.uz, xarid.uzex.uz) va **xarid.icppa.uz** (PF-259 farmonidagi portal, `docs/sources.md` #3 / R2) bilan **API integratsiya**. Takliflar **baholash bosqichida, bayonnoma va shartnomadan oldin** olinadi — skreyping va PDF o'qish o'rniga tuzilgan takliflar, narxlar, texnik ballar va yuborilgan vaqt.
- Risk har bir lot uchun ball va sabablarni API orqali qaytaradi; portal yoki qo'mita tizimlari ularni o'z ekranlarida ko'rsatadi.

**Qo'mita ochishi kerak bo'lgan yopiq ma'lumotlar, qimmati bo'yicha tartibda:**
| # | Ma'lumot | Egasi | Nima beradi (profil) | Kerakli huquqiy asos |
|---|---|---|---|---|
| 1 | Taklif **IP manzili**, **ERI imzolovchining JSHSHR**i, **fayl metama'lumoti** (muallif, yaratilgan vaqt) | UZEX | `same_ip`, `same_signer`, bir xil hujjatlar (A5, A7) | "Shaxsga doir ma'lumotlar to'g'risida"gi qonun + qo'mita vakolati; UZEX bilan idoralararo kelishuv |
| 2 | **Ta'sischilar va rahbarlar JSHSHR** bilan, ulushlari | Soliq qo'mitasi / davlat reyestri | `shared_person`, `shared_founder` (A5, B10) | Shaxsga doir ma'lumotlar qonuni; reyestrga kirish kelishuvi |
| 3 | **Qarindoshlik** (FHDY) | Adliya vazirligi — FHDY organlari | `relatives_link` (A5, B10) | Shaxsga doir ma'lumotlar qonuni; eng qat'iy — faqat so'rov bo'yicha, har bir ish uchun |
| 4 | Ishtirokchilar o'rtasidagi **elektron hisob-fakturalar** | Soliq qo'mitasi | `subcontract_to_loser` (g'olib yutqazganga to'laydi) | Shaxsga doir ma'lumotlar / soliq siri qoidalari |

Buyurtmachi ↔ yetkazib beruvchi signallari uchun komissiya a'zolarining JSHSHR'i ham kerak (buyurtmachi / UZEX, `docs/data_plan.md` C4). Mobil aloqa metama'lumoti (C5) **so'ralmaydi**: odatda sud ruxsati talab qilinadi; uning qonuniy o'rnini IP, imzolovchi va vaqt bosadi. Bitta signal (masalan, umumiy IP) yolg'iz o'zi yetarli emas — Rossiyada sud faqat umumiy IP va email'ga asoslangan FAS qarorini bekor qilgan (`docs/sources.md` #12). Shuning uchun Risk doim bir nechta signalni birga ko'radi.

| | |
|---|---|
| **Natijalar** | UZEX va xarid.icppa.uz API ulagichlari; 1–4 yopiq ma'lumot ulagichlari (loyihasi tayyor, demoda faqat sintetik sandbox); qizilni majburiy beradigan "qattiq" signallar (`same_ip`, `same_signer`, `shared_person`, `relatives_link`, `commission_supplier_link`, `docs/risk_framework.md` §2); ma'lumotlarni qayta ishlash kelishuvlari; xavfsizlik tekshiruvi. |
| **KPI** | Bayonnoma imzolanishidan oldin olingan lotlar ulushi; takliflar ochilgandan ballgacha bo'lgan vaqt; ishlash barqarorligi (uptime); Jahon banki ToR talabi "kamida 10 000 ta taklifni 5 daqiqada tahlil qilish" (**hali o'lchanmagan**); yangi labellarda chegaradagi precision ≥ 0.90 saqlanishi. |
| **Xavflar** | Idoralararo kelishuvlar uzoq cho'ziladi → pilot ochiq ma'lumotda davom etadi. Ayrim ma'lumotlar uchun huquqiy asos noaniq → faqat tasdiqlanganlari, yuqoridagi tartibda ulanadi. Buyurtmachi ↔ yetkazib beruvchi signallari buyurtmachiga sizib chiqishi → majburiy yo'naltirish + kirish nazorati + audit. Maxfiy ma'lumot xavfsizligi → mahalliy server, shifrlash, rolga asoslangan kirish (prototipda hali yo'q). |

### 3-bosqich — Kengaytirish: barcha hududlar (taklif: integratsiyadan keyin)
| | |
|---|---|
| **Natijalar** | xarid.icppa.uz yig'adigan barcha hududlar va platformalar (xarid.uzex.uz, xt-xarid.uz, new.cooperation.uz, tender.mc.uz, ebirja.uz — `docs/data_plan.md` §3.2). **Ruscha UI** to'liq (uz/ru/en lug'atlari `web/src/i18n/` da bor; ruscha qamrovi tekshiriladi). **Xodimlarga alertlar** (tizim ichidagi "Alertlar" sahifasi + email yoki Telegram, kanal kelishiladi). Xarid portalida buyurtmachi komissiyasi kabineti. Ko'rib chiqish natijalari asosida muntazam qayta o'qitish. Tejalgan mablag'ni hisoblash (ALICE tajribasi kabi). |
| **KPI** | Baholangan raqobatli xaridlar ulushi; kunlik qizil navbat xodimlar sig'imi ichida; chegaradagi precision vaqt o'tishi bilan barqaror (drift monitoringi); oyiga qaytgan ko'rib chiqish natijalari; o'zgartirilgan yoki bekor qilingan savdolardan tejalgan summa (hisoblash usuli kelishiladi). |
| **Xavflar** | Alertlar ko'pligidan charchash — Koreyadagi BRIAS oyiga 80+ belgi berib, tergovchilarni ortiqcha yuklagani aytiladi (`docs/sources.md` R12, hali tekshirilmagan) → qizil zonani kichik va sig'imga bog'langan holda ushlash. Til biriktiruvchilar moslashadi → bir nechta mustaqil signal + qayta o'qitish. Ma'lumot hajmi 10 baravar o'sishi (ToR) → ustunli Parquet saqlash; kengaytirishdan oldin yuklama testi. |

## 4. Yo'naltirish va ish tartibi
| Holat | Kim ko'radi | Tizim tavsiyasi |
|---|---|---|
| **Yetkazib beruvchi ↔ yetkazib beruvchi** signali (qoplovchi takliflar, navbat bilan yutish, birga qatnashish, affillangan ishtirokchilar) | **Buyurtmachi komissiyasi** (`/komissiya`) va qo'mita | Ishtirokchilardan tushuntirish so'rash; vakolat yetmasa qo'mitaga murojaat qilish |
| **Buyurtmachi ↔ yetkazib beruvchi** signali ("bog'langan" buyurtmachi, shu buyurtmachida takror yutish, komissiya a'zosi ↔ yetkazib beruvchi bog'lanishi) | **Faqat qo'mita** (`/nazorat`). Komissiya faqat "Qo'shimcha tekshiruv Raqobat qo'mitasi tomonidan o'tkazilmoqda." xabarini ko'radi | Shartnomani to'xtatib turishni so'rash-so'ramaslikni qo'mita hal qiladi |
| **Shoshilinch xarid** (favqulodda vaziyat, tez bajarilishi shart xizmat) | Yuqoridagidek | **Faqat alert** — shoshilinch belgilangan lot uchun "shartnomani to'xtatib turish" tavsiyasini API qabul qilmaydi (`api/review.py`) |
| **Kunlik navbat** | Qo'mita | `kunlik limit = xodimlar × bir inspektor kuniga ko'radigan lotlar`, boshqarma `/nazorat` da sozlaydi (koddagi 10 × 8 — vaqtinchalik qiymat). Qizil lotlar ball bo'yicha tartiblanadi; qolganlari "kuzatuvda" turadi |
| **Audit jurnali** | Qo'mita rahbariyati | Har bir holat, biriktirish, shoshilinch belgisi, sozlama o'zgarishi va komissiya harakati kim va qachon qilgani bilan yoziladi |
| **Qaror** | Inson | Holatlar: Yangi → Ko'rib chiqilmoqda → Asossiz / Buyurtmachiga ogohlantirish / Shartnomani to'xtatib turish tavsiyasi. Natijalar label bo'ladi |

Prototip haqida: hozir yo'naltirish baseline qoidalari belgilarini ikki kanalga moslaydi (`api/labels.py`, TODO bilan belgilangan); 2-bosqichda aniq signal turlari ishlatiladi (affillanganlik, umumiy shaxs, komissiya ↔ yetkazib beruvchi).

## 5. Jahon banki texnik topshirig'iga moslik
Manba: `docs/wb_tor_mapping.md` (qo'mita uchun ToR IDA 6431-UZ, `docs/sources.md` R7).

| # | ToR funksiyasi | Hozir ko'rsatiladi | Qisman | Integratsiya kerak |
|---|---|---|---|---|
| 1 | Takliflar orasidagi g'ayrioddiy narx og'ishlari | Barcha baholangan etender lotlarida narx pasayishi qoidalari; bayonnomasi o'qilgan lotlarda kartochkada ishtirokchilar narxi | Taklif screenlari (CV, spread, 1-2 o'rin farqi, boshlang'ich narxdagi yutqazgan taklif, QQS anomaliyasi) 665 ta bayonnomada hisoblangan, ballga hali kirmagan | Har bir lot uchun tuzilgan takliflar (UZEX API) |
| 2 | Bir xil aloqa ma'lumotlari, IP manzillar, email domenlari | — | — | IP, ERI imzolovchi, fayl metama'lumoti (UZEX); reyestrdagi telefon/email |
| 3 | Bir nechta tenderda kelishilgan qatnashish naqshlari | Birga qatnashish va lot topshirish qirralari, jamoalar bilan tarmoq grafi (`/tarmoq`) | Rad etish → zaxira g'olib zanjirlari oflayn hisoblangan, ballga hali kirmagan | Firmalarni birga qatnashishdan tashqari bog'lash uchun ta'sischilar / qarindoshlik |
| 4 | Shubhali vaqt (takliflar qisqa oraliqda yuborilgan) | — | Bayonnomalardan ≤ 10 daqiqa farqli takliflar oflayn hisoblangan (P6), ballga hali kirmagan | Barcha lotlar uchun taklif yuborilgan vaqt (UZEX) |
| 5 | Xodimlar uchun avtomatik alertlar va tahliliy hisobotlar | Shartnomagacha navbat, lot bo'yicha PDF hisobot, CSV eksport, komissiya oynasi | Email / Telegram alertlari hali yo'q | Qo'mita tizimlariga uzatish |

Nofunksional talablar: precision ≥ 90% / recall ≥ 85% — **O'zbekiston labellarisiz hozircha o'lchab bo'lmaydi; yuqoridagi pilot rejasiga qarang.** 10 000 taklif 5 daqiqada — hali o'lchanmagan. O'zbek + rus tili — o'zbekcha to'liq, ruscha lug'at bor. Tushuntiriladigan natija — har bir lotga 3 tagacha o'zbekcha sabab. Qarorni inson qabul qiladi — ha. Ma'lumot O'zbekistonda — mahalliy serverda Docker.

## 6. Xarajat va resurslar (sifat jihatidan)
- **Infratuzilma:** Docker Compose (API + web) ishlaydigan bitta mahalliy server. Modellar (logistik regressiya, daraxt ansambllari, IsolationForest) GPU talab qilmaydi. Byudjet raqamlari: `[TODO: source]`.
- **Dasturiy ta'minot:** ochiq kodli stek (Python, FastAPI, scikit-learn, LightGBM, React); repo MIT litsenziyasi ostida; litsenziya to'lovi yo'q.
- **Qo'mita tomoni:** boshqarma xodimlari — ko'rib chiquvchilar (asosiy xarajat ularning vaqti, navbat hajmini ham shu belgilaydi); server va integratsiya uchun IT mas'ul; ma'lumot kelishuvlari uchun huquqshunoslar.
- **Ishlab chiquvchi tomoni:** ML/ma'lumot muhandisi, backend/DevOps muhandisi; ruscha UI va alertlar uchun frontend ishi.
- **Hamkorlar:** UZEX, ICPPA (xarid.icppa.uz), Soliq qo'mitasi, Adliya vazirligi (FHDY).

## 7. Huquqiy asos va muvofiqlik
- "Raqobat to'g'risida"gi qonun **O'RQ-850, 19- va 29-moddalar** — https://lex.uz/ru/acts/6518383 — **tekshirilishi kerak** (`docs/sources.md` R3). Ma'muriy javobgarlik to'g'risidagi kodeks 178-modda — tekshirilishi kerak (R3).
- Prezident farmoni **PF-259** (26.12.2025) — davlat xaridlarida raqobat va shaffoflik (`docs/sources.md` #3, R2 — havola va tafsilotlar tekshiriladi).
- **"Shaxsga doir ma'lumotlar to'g'risida"gi qonun** (`[TODO: source — qonun raqami va lex.uz havolasi]`): har bir yopiq ma'lumot uchun hujjatlashtirilgan huquqiy asos; faqat zarur maydonlar; **ma'lumot O'zbekistonda qoladi** (mahalliy server); YTT niqoblanadi; komissiya a'zolari ismi ko'rsatilmaydi; kirishlar jurnalga yoziladi.
- Signal, ayblov emas: har bir PDF/CSV ogohlantirish matni bilan tugaydi; tizim o'zi hech kimni jazolay yoki to'xtata olmaydi.

## 8. Qo'mitaga ochiq savollar
1. 2-bosqichdagi yopiq ma'lumotlardan qaysi biriga qo'mitaning hozir qonuniy kirish huquqi bor?
2. 2025-yilgi tasdiqlangan ishlarni labellash uchun lot ID (yoki STIR + sana) ko'rinishida berish mumkinmi?
3. Pilot uchun qaysi hudud va platforma?
4. Alert kanali (tizim ichida, email, Telegram) va ko'rib chiqish muddati.
5. Komissiya a'zolarining JSHSHR'i qayerda saqlanadi — UZEX'dami yoki buyurtmachidami?
