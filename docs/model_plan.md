# Model rejasi (ML metodologiyasi)

Versiya: 2026-12-02 (qayta yozildi) · Loyiha: **Risk** · Holat: ish tartibi jamoa bilan kelishilgan, model hali tanlanmagan.

**Asosiy tamoyil (jamoa qarori):** hech narsa oldindan belgilanmaydi. Na model, na qizil ulushi, na chegara. Avval ma'lumot to'planadi va tahlil qilinadi. Model va chegara **test to'plamidagi metrikalar** bo'yicha tanlanadi.

## Ish tartibi
```
1. Ma'lumot to'plash         etender bitimlar ✅, icppa ✅, bayonnomalar ⏳, labelli tashqi datasetlar ❓
2. Feature EDA               har bir feature: turi (numerical / categorical), taqsimot, bo'sh qiymatlar,
                             korrelyatsiya, target bilan bog'liqlik
3. Target (y) aniqlash       qaysi ma'lumot "til biriktirish = 1" deyishga asos bo'ladi (pastda)
4. Train / test bo'lish      vaqt bo'yicha + buyurtmachi/firma bo'yicha guruhlab (leakage'ga qarshi)
5. Bir nechta modelni o'qitish va bir xil test to'plamida baholash
6. Metrikasi eng yaxshi model tanlanadi; qaror chegarasi ham test metrikalaridan tanlanadi
```

## 3. Target (y) — eng muhim savol
Supervised model va train/test metrikalari uchun **real label** kerak. Variantlar:

| Manba | Nima beradi | Reallik | Holat |
|---|---|---|---|
| **Tashqi labelli datasetlar** — Imhof & Wallimann (Okinawa/Yaponiya, Shveytsariya, Italiya kartellari); Fazekas va boshq. (7 Yevropa davlati, 73 ta tasdiqlangan kartel ishi, 15 000+ shartnoma) | Sud yoki raqobat organi tasdiqlagan kartel takliflari va shartnomalari | ✅ real label | Mendeley Data'da ochiq; yuklab olish uchun ruxsat kutilmoqda |
| O'zbekiston real holatlari (qo'mita e'lonlari, icppa shikoyatlari — 113 ta) | Kichik validatsiya to'plami | ✅ real, lekin juda kam | Manbalar yig'ilishi kerak |
| Sintetik injeksiya (real ma'lumotga sun'iy kartel naqshlari qo'shiladi) | Har bir sxema bo'yicha "topdimi" testi | ⚠ sun'iy — faqat qo'shimcha stress-test, asosiy metrika emas | Bayonnomalardan keyin |
| Qoidalardan hosil qilingan labellar (weak labels) | Ko'p label | ⚠ doiraviy: model qoidalarni qayta o'rganadi. Asosiy metrika sifatida ishlatilmaydi | Faqat zarurat bo'lsa |

**Taklif:** asosiy o'qitish va metrika **tashqi real labelli datasetlarda**, bayonnomalardagiga mos feature'lar bilan qilinadi. Bular taklif narxlari bo'yicha skrininglar: CV, nisbiy masofa (RD), spread, skewness, kurtosis, 1-va 2-o'rin orasidagi farq, ishtirokchilar soni. Feature'lar ikkala tomonda bir xil hisoblangani uchun tanlangan model O'zbekiston bayonnomalariga qo'llanadi. O'zbekiston real holatlari qo'shimcha validatsiya uchun ishlatiladi.

## 2. Feature turlari (dastlabki ro'yxat — EDA'dan keyin aniqlanadi)
| Guruh | Misollar | Turi |
|---|---|---|
| Taklif narxlari (bayonnoma) | CV, RD, spread, skewness, kurtosis, g'olib–2-o'rin farqi, yutqazgan narxi / boshlang'ich narx | numerical |
| Raqobat | ishtirokchilar soni, malakadan o'tmaganlar ulushi | numerical |
| Baholash | baholash usuli (ball / narx), texnik ballar bir xilmi | categorical / binary |
| Tarix (faqat oldingi lotlar) | g'olibning shu buyurtmachidagi ulushi, juftlik takrorlanishi, "doim 2-o'rin" | numerical |
| Kontekst | buyurtmachi turi, hudud, tovar toifasi (icppa klassifikator kodi), oy | categorical |
| Vaqt | takliflar orasidagi daqiqalar | numerical |

## 5. Taqqoslanadigan modellar
| Model | Nega ro'yxatda |
|---|---|
| Logistic regression | Oddiy, tushuntiriladigan baseline |
| Random Forest | Kartel skrining adabiyotida ko'p ishlatiladi (Huber & Imhof) |
| LightGBM / XGBoost | Jadvalli ma'lumotda odatda eng kuchli |
| CatBoost | Categorical feature'lar (hudud, toifa, usul) ko'p bo'lsa, ularni o'zi to'g'ri ishlaydi |
| IsolationForest | Label'siz baseline (engine v1). Taqqoslash uchun qoladi |
| Faqat qoidalar | Ekspert baseline |

## 6. Metrikalar va tanlash
- Sinflar nomutanosib (kartel kam), shuning uchun accuracy emas: **PR-AUC**, **ROC-AUC**, **precision / recall / F1** tanlangan chegarada, **precision@k** (risk bo'limi ko'rib chiqa oladigan k ta lot).
- Bo'lish: tashqi datasetlarda — kartel ishlari bo'yicha guruhlab (bir ishning lotlari train va testga bo'linib ketmasligi uchun) va mamlakatlar bo'yicha "boshqa mamlakatda test" (transfer qanchalik ishlashini ko'rsatadi).
- **Qaror chegarasi (qizil / yashil):** oldindan berilmaydi. Test to'plamida precision–recall egri chizig'idan tanlanadi va jamoa bilan kelishiladi. Shundan keyin O'zbekiston ma'lumotida qizil ulushi qancha chiqsa, shuncha deb hisobot qilinadi.
- Hamma natija `docs/benchmark.md` ga yoziladi: har bir model, har bir metrika, qanday qayta ishlatish mumkin.

## Engine v1 haqida
`ml/engine.py` — bayonnomalar va labellar kelguncha qurilgan **vaqtinchalik baseline** (qoidalar + IsolationForest). Undagi 0–100 ball **percentile asosida kalibrlangan**: qizil ulushi (~3%) kalibrlash tanlovidan kelib chiqadi, ma'lumotdan emas. Shuning uchun bu raqam real topilma sifatida ishlatilmaydi. Yuqoridagi jarayon natijasida tanlangan model uni almashtiradi.
