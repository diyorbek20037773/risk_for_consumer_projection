# Risk profillari: til biriktirish usuli → signal → kimga → qachon

Versiya: 2026-12-02 · Loyiha: **Risk** · Asos: foydalanuvchi ko'rsatmasi va mentor suhbati (2026-12-02), `docs/collusion_typology.md`

## 1. Asosiy tamoyillar (foydalanuvchi va mentor bilan kelishilgan)
1. **"До" kontrakt.** Alert shartnoma imzolanishidan **oldin** beriladi: g'olib aniqlangan, bayonnoma shakllangan yoki shakllanmoqda, shartnoma hali tuzilmagan. Mentor: "posle" ishlash kech, qurilish yarmigacha borgan bo'lishi mumkin; nazorat bo'limi (8 kishi) hozir asosan "posle" ishlaydi.
2. **Kimga borishi til biriktirish turiga bog'liq:**
   - **Yetkazib beruvchi ↔ yetkazib beruvchi** (A guruhi) → **buyurtmachining xarid komissiyasi / ishchi guruhi** ko'radi. Komissiya o'zi qaror qiladi; vakolati yetmasa, Raqobat qo'mitasiga murojaat qiladi.
   - **Buyurtmachi ↔ yetkazib beruvchi** (B guruhi) → **faqat Raqobat qo'mitasining risk bo'limi** ko'radi, buyurtmachiga ko'rinmaydi (manfaatdor tomon o'zi haqidagi signalni ko'rmasligi kerak). Qo'mita telefon yoki xat orqali shartnomani to'xtatib tura oladi (mentor).
3. **Ish hajmi hisobga olinadi.** O'zbekistonda xaridlar juda ko'p. Shuning uchun qizil signallar **navbat** bo'lib turadi: kuniga ko'rib chiqiladigan soni = xodimlar soni × bir xodim kuniga ko'rib chiqa oladigan lotlar soni. Bu raqamni tashkilot belgilaydi, model emas.
4. **Shoshilinch xaridlar** (favqulodda vaziyat, tez bajarilishi shart xizmatlar) uchun alohida belgi: alert beriladi, lekin to'xtatish tavsiya etilmaydi (mentor: "shunaqa xaridlar borki, uni zudlik bilan qilish kerak").
5. **Signal, ayblov emas.** Yakuniy qaror inson tomonidan (`legal-guardrails`).

## 2. Hajm: real raqamlar (bizning ma'lumot, oxirgi 12 oy)
| Manba | Kuniga (ish kuni), mediana | 90-persentil |
|---|---|---|
| etender.uzex.uz — tugagan tender/tanlovlar | 58 | 87 |
| xarid.icppa.uz — raqobatli xaridlar (tender, eng yaxshi taklif, auksion, kichik xarid) | 318 | 441 |

**"До" oynasi ma'lumotda bor:** holati "Баённома шакллантирилган" (bayonnoma tuzilgan, shartnoma hali yo'q) bo'lgan **1 869 ta lot** mavjud, ulardan **231 tasi 2026-yil 1–2 dekabrda** paydo bo'lgan. Demoda "Bugun shartnoma kutayotgan lotlar" ro'yxati sifatida ko'rsatiladi.

**Navbat kalkulyatori (dashboard'da sozlanadi):** `kunlik_limit = xodimlar × lot_kuniga`. Masalan 8 xodim × 10 lot = 80 lot/kun (misol, tashkilot belgilaydi). Shu kunning signallari ball bo'yicha tartiblanadi; limitdan oshganlari keyingi kunga o'tmaydi, "kuzatuvda" holatida qoladi. Model chegarasi (qizil/yashil) baribir test metrikalaridan tanlanadi (`docs/model_plan.md`). Navbat faqat qizillarni ko'rib chiqish tartibini belgilaydi.

## 3. Profillar
Belgilar: ✅ hozirgi ochiq ma'lumot bilan · 🟡 bayonnoma yoki qo'shimcha ochiq ma'lumot bilan · 🔴 faqat integratsiya bilan (hakatonda sintetik sandbox)

### A. Yetkazib beruvchi ↔ yetkazib beruvchi → buyurtmachi komissiyasiga
| Profil | Asosiy signallar | Ma'lumot | Qachon yonadi | Komissiyaga tavsiya |
|---|---|---|---|---|
| **A1 Soxta taklif** | yutqazgan narxi boshlang'ich narxning 99–100% i; yutqazganlar bir-biriga juda yaqin, g'olibdan uzoq (RD, CV); QQS anomaliyasi; bir xil yakuniy narxlar | Bayonnoma 🟡 | Takliflar baholangach, bayonnoma imzolanishidan oldin | Takliflarni qayta ko'rib chiqish; ishtirokchilardan tushuntirish so'rash |
| **A2 Navbat bilan yutish** | doim bir xil 3–5 firma; g'alabalar teng taqsimlangan; navbat bilan almashish | Ishtirokchilar tarixi 🟡 | G'olib aniqlanganda | Guruh tarixi ilova qilinadi; qo'mitaga xabar berish tavsiyasi |
| **A3 Rad etish → zaxira g'olib zanjiri** | g'olib rad etadi, lot zaxira g'olibga o'tadi; juftlik takrorlanadi, ikki tomonlama yoki yopiq halqa | Bitimlar ✅ (`ml/refusal_chains.py`: 2 211 lot, 158 takroriy juftlik, 29 ikki tomonlama, 10 halqa) | G'olib rad etgan zahoti, lot zaxira g'olibga berilishidan oldin | Zaxira g'olibga avtomatik o'tkazmaslik; qayta e'lon qilishni ko'rib chiqish |
| **A4 Bozorni bo'lib olish** | firma faqat o'z hududida/buyurtmachisida yutadi, boshqasining "hududida" qatnashmaydi | icppa hudud ✅ + ishtirokchilar 🟡 | G'olib aniqlanganda | Raqobatchilar tarixini ko'rsatish |
| **A5 Affillangan ishtirokchilar** | bir xil manzil/telefon/ro'yxatdan o'tgan sana 🟡; bir xil ta'sischi, IP, ERI imzolovchi, bank 🔴 | Reyestr 🟡, UZEX loglari / Soliq 🔴 | Takliflar ochilganda | Affillangan takliflarni alohida baholash (qonun bo'yicha) |
| **A6 "Uxlab yotgan" auksion** | narx deyarli tushmagan, 1–2 qadam | icppa auksion ✅ | Auksion yopilganda | Natijani qayta ko'rib chiqish |
| **A7 Bir xil hujjatlar / vaqt** | bir xil texnik ballar; takliflar bir necha daqiqa farq bilan 🟡; bir xil fayl muallifi, IP 🔴 | Bayonnoma 🟡, UZEX 🔴 | Takliflar ochilganda | Hujjatlarni solishtirish |

### B. Buyurtmachi ↔ yetkazib beruvchi → faqat Raqobat qo'mitasi risk bo'limiga
| Profil | Asosiy signallar | Ma'lumot | Qachon yonadi | Qo'mitaga tavsiya |
|---|---|---|---|---|
| **B8 Bitta firmaga moslangan talablar** | yagona ishtirokchi; raqiblar doim malakadan o'tmaydi ("to'ldiruvchi" ishtirokchi); g'olibni sub'ektiv ekspert bali hal qiladi | Bitimlar ✅ + bayonnoma 🟡 | Bayonnoma tuzilayotganda | Shartnomani to'xtatib turib tekshirish |
| **B9 Xaridni bo'lib yuborish** | bir buyurtmachi + bir yetkazib beruvchi + bir tovar kodi + qisqa davr, summalar limitdan sal past | icppa ✅ (e-do'kon ma'lumoti kerak 🟡) | Ikkinchi bo'lak xarid qilinganda | Xaridlarni birlashtirib tekshirish |
| **B10 "Yaqin" firma** | g'olib shu buyurtmachida haddan tashqari ko'p yutadi; buyurtmachi va g'olib bir manzilda ✅/🟡; komissiya a'zosi ↔ g'olib rahbari/ta'sischisi, qarindoshlik 🔴 | Bitimlar ✅, reyestr 🟡, JSHSHR/FHDY 🔴 | G'olib aniqlanganda | Komissiya tarkibini va bog'liqlikni tekshirish |
| **B11 Qisqa muddat, yashirin e'lon** | taklif berish muddati juda qisqa; bayram arafasida e'lon; kam ishtirokchi | `GetTrade` sanalari 🟡 | E'lon chiqqanda (eng erta bosqich) | Muddatni uzaytirish tavsiyasi |

## 4. Huquqiy kontekst (mentor so'zi bilan; manba tekshirilishi kerak)
- "Raqobat to'g'risida"gi qonun, 42-modda: tender savdolarini buzish uchun 3% jarima, til biriktirish bo'lsa yana 5% (ma'muriy javobgarlik). **[TODO: lex.uz havolasi bilan tekshirish — research sessiyasi O'RQ-850 ning 19- va 29-moddalarini keltirgan]**
- Davlat xaridlari sohasidagi buzilishlarni Davlat xaridlari boshqarmasi aniqlaydi; til biriktirish raqobatga zid harakat sifatida Raqobat qo'mitasi vakolatiga o'tadi.

## 5. Tizimda qanday ishlaydi (oqim)
```
Yangi lot (e'lon → takliflar → baholash → bayonnoma → shartnoma)
   │  har bosqichda tegishli profillar ishga tushadi
   ▼
Profil signallari → model balli (0–100) → qizil / yashil
   │
   ├─ A guruhi qizil → buyurtmachi komissiyasi kabinetida "Risk xulosasi" (ishtirokchilarni solishtirish)
   ├─ B guruhi qizil → Raqobat qo'mitasi risk bo'limi navbatiga (buyurtmachiga ko'rinmaydi)
   └─ Shoshilinch xarid belgisi → alert bor, to'xtatish tavsiyasi yo'q
   ▼
Kunlik navbat (xodimlar × lot/kun) → ko'rib chiqish → holat: asossiz / tekshiruvga / tasdiqlandi
   ▼
Natijalar modelga qaytadi (real label sifatida)
```
