# Model rejasi (ML yondashuvi)

Versiya: 2026-12-02 · Holat: **taklif, jamoa tasdig'ini kutmoqda**

## 1. Masala qanday qo'yiladi
- **Vazifa:** har bir lotni (va ishtirokchilar juftligini) til biriktirish ehtimoli bo'yicha tartiblash va **ikki darajali qaror** chiqarish: 🔴 qizil (tekshiruvga tavsiya) / 🟢 yashil.
- **Qiyinchilik:** haqiqiy label yo'q ("bu lot kartel edi" degan tasdiqlangan ro'yxat yo'q). Musbat sinf juda kam (taxminan 2–5%). Har bir qaror tushuntirilishi shart.
- **Ma'lumot:** lot darajasi (91 ming bitim, hozir bor) + taklif darajasi (bayonnomalar: barcha narxlar, ballar, vaqt; ~3 ming lot yig'ilmoqda) + tarmoq (kim kim bilan qatnashadi).

## 2. Engine v1 dagi IsolationForest — nega asosiy model bo'lishi kerak emas
v1 da IsolationForest bayonnomalar kelguncha **tez baseline** sifatida olindi. Senior nuqtai nazardan uning cheklovlari:
1. U "g'alati"ni topadi, "til biriktirish"ni emas. Juda katta yoki juda kichik lot ham anomaliya bo'ladi. v1 da bu faqat "narx kutilganidan kam tushgan" tomonni qo'lda filtrlash bilan yamalgan.
2. Uni maqsadga qarab sozlab bo'lmaydi. Natijani benchmark bilan yaxshilash mexanizmi yo'q.
3. SHAP u yerda "daraxtdagi yo'l uzunligi"ni tushuntiradi. Bu komissiya uchun tushunarli sabab emas.

**Xulosa:** IsolationForest asosiy modeldan **taqqoslash uchun baseline**ga tushiriladi.

## 3. Taklif etilgan asosiy yondashuv: kuchsiz nazorat (weak supervision) + gradient boosting
```
Sxemalar (A1–B11) → labeling functions (har biri: "kartel" / "toza" / "bilmayman")
        ↓  birlashtirish (label model: ovoz berish + ishonch)
   ehtimoliy labellar  +  sintetik kartel stsenariylari (musbat namunalar)
        ↓
   LightGBM klassifikator (monotonik cheklovlar bilan)  → kalibrlangan ehtimol (isotonic)
        ↓
   0–100 ball → chegara → 🔴 / 🟢      SHAP TreeExplainer → "nega" (feature nomi + qiymati)
```
- **Labeling functions** — `docs/collusion_typology.md` dagi sxemalar kodga o'tadi. Masalan: "yutqazgan narxi = boshlang'ich narx va doim 2-o'rinda" → kartel; "5+ ishtirokchi va narx 20%+ tushgan" → toza; qolganlari → bilmayman.
- **Nega LightGBM:** jadvalli ma'lumotda eng kuchli usul. Feature'lar orasidagi o'zaro ta'sirni o'rganadi, ya'ni qoidalarni shunchaki takrorlamaydi. Tez ishlaydi. **SHAP aniq va to'g'ri tushuntiradi.** Monotonik cheklov bilan esa mantiqsiz natija bermaydi (masalan, "takroriy g'alaba ko'paysa, risk kamaymaydi").
- **Label leakage'dan himoya:** labeling functions bir guruh feature'lardan (bayonnoma naqshlari) quriladi, model esa kengroq to'plamda o'qitiladi. Baholash **sintetik injeksiya** ustida qilinadi, u labellarni yasashda ishlatilmaydi.
- **Vaqt bo'yicha bo'linish:** o'qitish eski lotlarda, test yangilarida (tender paytidagi real holatga o'xshash).

## 4. Qo'shimcha komponentlar (vaqt bo'lsa)
| Komponent | G'oya | Qachon |
|---|---|---|
| Taklif skrining modeli (transfer) | Xorijiy **real labelli** kartel ma'lumotida (Shveytsariya, Yaponiya — Huber & Imhof) narx-skrining feature'lari (CV, RD, skewness, kurtosis, spread) bo'yicha klassifikator o'qitiladi. Uning ehtimoli bizning modelga bitta feature bo'ladi | Dataset ochiqligi tasdiqlansa |
| Graf feature'lari | Birga qatnashish grafi: Jaccard, "doim 2-o'rin", Louvain jamoasi statistikasi → LightGBM'ga | Bayonnomalar kelgach |
| GNN | 48 soatga sig'maydi → joriy etish rejasida | — |

## 5. Baholash (benchmark) va model tanlash
Bir xil benchmark'da 3 ta model taqqoslanadi: **(0) faqat qoidalar, (1) IsolationForest, (2) weak-supervision LightGBM**.
- **Sintetik injeksiya:** real ma'lumotning test qismiga har bir sxemadan (soxta taklif, navbat bilan yutish, bozorni bo'lish, "uxlab yotgan" auksion, affillangan firmalar...) yuzlab sun'iy holat qo'shiladi. O'lchanadi: recall@top-3%, precision@top-3%, PR-AUC — har bir sxema bo'yicha alohida.
- **Real tekshiruv:** ommaviy e'lon qilingan holatlarga o'xshash naqshlar (masalan, bayonnomalarda ko'ringan "bir juftlik, bir xil narx va ballar" seriyalari) yuqorida turadimi.
- **Tanlov qoidasi:** precision@top-3% va PR-AUC eng yuqori bo'lgan model asosiy bo'ladi. Natijalar `docs/benchmark.md` ga yoziladi.
- **Ikki darajali chegara:** benchmark'da kerakli aniqlik (masalan, precision ≥ X) va qizil ulush 2–5% bo'ladigan nuqtada tanlanadi.

## 6. Ketma-ketlik
1. ✅ v1 baseline (qoidalar + IsolationForest) — ishlaydi, ikki darajali.
2. ⏳ Bayonnomalar (~3,6 soat) → taklif darajasidagi feature'lar.
3. Sintetik injeksiya + benchmark asosi.
4. Labeling functions → LightGBM → taqqoslash → tanlash.
5. Tanlangan model API va dashboard'ga ulanadi.
