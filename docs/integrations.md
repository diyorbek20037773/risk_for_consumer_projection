# Integratsiyalar katalogi (VM-653, 4-band)

Holat: **real** — bugun ochiq ma'lumotdan ishlatilmoqda; **sintetik** — integratsiya ssenariysi uchun SINTETIK oqim (dashboardda "SINTETIK" belgisi bilan); **rejada** — ko'rsatilmaydi. Sintetik oqimda faqat taxalluslar (SF-/SL-).

## UZEX (etender.uzex.uz, xarid.uzex.uz) — savdo operatori

- **Holat:** real+sintetik — Bitimlar va bayonnomalar (narxlar, ballar, vaqt) — REAL, ochiq. IP, ERI, qurilma — SINTETIK.
- **Keladigan ma'lumot:** barcha takliflar (yutqazganlar ham) real vaqtda, bayonnomadan oldin; taklif yuborilgan vaqt (soniyagacha); taklif yuborilgan IP manzil; ERI sertifikati egasi (JSHSHR); qurilma/brauzer izi; hujjat metama'lumoti (muallif, dastur, yaratilgan vaqt); zakalat/bank kafolati
- **Chastota / usul:** real vaqt (webhook) yoki har 15 daqiqada · REST API + webhook, VPN/hukumat tarmog'i
- **Ochiladigan indikatorlar:** same_ip, same_esign, fast_submissions, cover_pair, perennial_runner_up
- **VM-653:** 2-ilova №22 (bir shaxs bergan takliflar), №9 (soxta taklif), №11
- **Huquqiy asos:** VM-653 4-band; operator bilan ma'lumot almashish bitimi

## Davlat xaridlari portali (xarid.icppa.uz) — Sanoat kooperatsiyasi va davlat xaridlari agentligi

- **Holat:** real — Lotlar, ENKT kodi, viloyat/tuman — REAL, ochiq API (12 oy).
- **Keladigan ma'lumot:** lot va reja-jadval; ENKT tovar kodi; viloyat, tuman; texnik topshiriq matni; malaka talablari; shikoyatlar
- **Chastota / usul:** kuniga 1 marta (hozir), real vaqt (integratsiyada) · ochiq REST API
- **Ochiladigan indikatorlar:** brand_in_spec, captive_customer (bozor ta'rifi)
- **VM-653:** 2-ilova №1–3
- **Huquqiy asos:** ochiq ma'lumot (manba ko'rsatiladi)

## Adliya vazirligi — yuridik shaxslar yagona davlat reyestri (my.gov.uz tadbirkorlar moduli)

- **Holat:** real+sintetik — Manzil va ro'yxatdan o'tgan sana (orginfo.uz, 1 649 firma) — REAL. Ta'sischilar, ulushlar, rahbar — SINTETIK.
- **Keladigan ma'lumot:** ta'sischilar (JSHSHR/STIR) va ulushlar; rahbar (JSHSHR); ro'yxatdan o'tgan sana; yuridik manzil; o'zgarishlar tarixi
- **Chastota / usul:** kuniga 1 marta (o'zgarishlar) · SOAP/REST (Yagona interaktiv davlat xizmatlari portali orqali)
- **Ochiladigan indikatorlar:** same_founder, registered_same_period, same_address, new_firm_winner
- **VM-653:** 1-nizom (affillanganlik: ulush, rahbarlik), 2-ilova №8, №21, №23
- **Huquqiy asos:** VM-653 1-nizom; 4-band

## FHDY arxivi (Adliya vazirligi) — fuqarolik holati dalolatnomalari

- **Holat:** sintetik — Qarindoshlik bog'lanishlari — SINTETIK.
- **Keladigan ma'lumot:** yaqin qarindoshlar: ota-ona, aka-uka, opa-singil, farzandlar, er-xotin va ularning qarindoshlari (JSHSHR bo'yicha)
- **Chastota / usul:** so'rov bo'yicha (JSHSHR → qarindoshlar) · himoyalangan so'rov API, har bir so'rov jurnalga yoziladi
- **Ochiladigan indikatorlar:** relative_founders, official_relative
- **VM-653:** 1-nizom (yaqin qarindoshlik), manfaatlar to'qnashuvi
- **Huquqiy asos:** VM-653 1-nizom; shaxsga doir ma'lumotlar qonuni

## Yagona milliy mehnat tizimi (Bandlik va kambag'allikni qisqartirish vazirligi)

- **Holat:** sintetik — Kim qayerda ishlaydi — SINTETIK.
- **Keladigan ma'lumot:** xodim (JSHSHR) → ish beruvchi (STIR); lavozim; ishga kirgan/chiqqan sana
- **Chastota / usul:** kuniga 1 marta · REST API
- **Ochiladigan indikatorlar:** shared_staff (raqobatchilarda bir buxgalter/xodim), commission_conflict (komissiya a'zosi ishtirokchida ishlagan)
- **VM-653:** 1-nizom, 2-ilova №22
- **Huquqiy asos:** VM-653 1-nizom

## Soliq qo'mitasi — e-faktura (ESF), soliq to'lovchi reyestri, hisobotlar

- **Holat:** sintetik — E-faktura bog'lanishlari, aylanma, xodimlar soni — SINTETIK.
- **Keladigan ma'lumot:** e-faktura: sotuvchi ↔ xaridor, summa, sana; QQS to'lovchi holati; aylanma, xodimlar soni; soliq hisobotlari yuborilgan IP; kontakt telefoni; soliq qarzi
- **Chastota / usul:** kuniga 1 marta (e-faktura — real vaqt) · REST API (my.soliq.uz backend)
- **Ochiladigan indikatorlar:** einvoice_link, subcontract_to_loser (g'olib yutqazganga to'laydi), shell_firm (xodimsiz, aylanmasiz), same_phone
- **VM-653:** 2-ilova №11, №22, 17-d
- **Huquqiy asos:** VM-653 4-band; Soliq kodeksi (soliq siri — faqat vakolatli organ)

## Bojxona qo'mitasi — yuk bojxona deklaratsiyalari (YuBD)

- **Holat:** sintetik — Import deklaratsiyalari va brokerlar — SINTETIK.
- **Keladigan ma'lumot:** importer (STIR); bojxona brokeri; xorijiy yetkazib beruvchi; TN VED kodi; bojxona qiymati
- **Chastota / usul:** kuniga 1 marta · REST API
- **Ochiladigan indikatorlar:** customs_link (umumiy broker/xorijiy yetkazib beruvchi), overpricing (taklif narxi ≫ import qiymati)
- **VM-653:** 2-ilova №7, 17-d
- **Huquqiy asos:** VM-653 4-band

## Qimmatli qog'ozlar markaziy depozitariysi

- **Holat:** sintetik — AJ aksiyadorlari — SINTETIK.
- **Keladigan ma'lumot:** aksiyadorlik jamiyatlari aksiyadorlari va ulushlari
- **Chastota / usul:** haftada 1 marta · REST API
- **Ochiladigan indikatorlar:** same_founder (AJ)
- **VM-653:** 1-nizom
- **Huquqiy asos:** VM-653 1-nizom

## Benefitsiar mulkdorlar ro'yxati

- **Holat:** sintetik — Yakuniy egalari — SINTETIK.
- **Keladigan ma'lumot:** yakuniy benefitsiar (JSHSHR); egalik zanjiri
- **Chastota / usul:** haftada 1 marta · REST API
- **Ochiladigan indikatorlar:** same_beneficiary
- **VM-653:** 1-nizom
- **Huquqiy asos:** VM-653 1-nizom

## Majburiy ijro byurosi, insofsiz ijrochilar reyestri

- **Holat:** real — Bayonnomadagi malaka tekshiruvi natijalari orqali — REAL.
- **Keladigan ma'lumot:** qarzdorlik; insofsiz ijrochilar ro'yxati
- **Chastota / usul:** har savdoda · bayonnoma (hozir), API (integratsiyada)
- **Ochiladigan indikatorlar:** qualification context
- **VM-653:** —
- **Huquqiy asos:** ochiq/operator

## Markaziy bank / tijorat banklari — bank kafolatlari va to'lovlar

- **Holat:** rejada — Hozir ko'rsatilmaydi; alohida qonuniy asos kerak.
- **Keladigan ma'lumot:** bank kafolati: bank, filial, berilgan vaqt; shartnomadan keyingi to'lovlar (g'olib → yutqazgan)
- **Chastota / usul:** — · —
- **Ochiladigan indikatorlar:** same_guarantee_branch_time, side_payment
- **VM-653:** 2-ilova №9
- **Huquqiy asos:** bank siri — sud/qonun bilan

## Raqobat qo'mitasi ichki bazasi — ko'rilgan ishlar va qarorlar

- **Holat:** rejada — Pilotda ulanadi: modelni o'qitish uchun REAL labellar (eng muhim manba).
- **Keladigan ma'lumot:** ish raqami, lotlar, firmalar; qaror (tasdiqlangan/rad); jarima; sxema turi
- **Chastota / usul:** har qarorda · ichki API
- **Ochiladigan indikatorlar:** label (y) — aniqlikni o'lchash va qayta o'qitish
- **VM-653:** 2-nizom 11-band
- **Huquqiy asos:** qo'mita ichki

## Sintetik oqim (oxirgi 30 kun)

| Manba | Hodisalar |
|---|---|
| beneficiary | 7 |
| customs | 37 |
| fhdy | 56 |
| labor | 28 |
| registry | 737 |
| tax | 104 |
| uzex | 4,238 |
