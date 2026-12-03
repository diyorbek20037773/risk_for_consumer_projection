# PROMPT: Risk demo videosi — kinematik kirish animatsiyasi + 2 daqiqalik yakuniy video

## 0. Kontekst (o'qib chiq, keyin boshla)
- Loyiha: **Risk** (jamoa NeoTech, AI-10 "Tenderlarda til biriktirishni aniqlash"). Repo: `D:\myprojects\hackathon_consumer_protection`. Avval `CLAUDE.md` ni o'qi.
- Mavjud demo video: `docs/friend_app/final/Risk_demo_pro.mp4` (1:46, 1920×1080, o'zbekcha ovoz bilan). U `scripts/demo_video_pro.py` bilan yasalgan. Bu skript modulli: sahnalar, yozuvlar, ring/spotlight, `--scenes`. Ovoz `scripts/tts_gemini.py` orqali chiqadi (Gemini TTS, ovoz "Kore" (foydalanuvchi tanlagan), kesh `docs/friend_app/final/tts_cache/`).
- Hozirgi sahnalar: umumiy (ma'lumot oqimi) → agent jurnali → bosh sahifa → lot kartochkasi → lot 78/100 → tarmoq + halqalar → komissiya a'zosi → yakuniy kartochka.
- Ilova: http://46.8.194.107:8090 (hamkorning build'i).
- **Hamkor ilovani yangiladi (2026-12-04).** Shuning uchun **"/" va /tarmoq sahnalarini yangi build'dan qayta yoz**. Yozishdan oldin sayt ochilishini tekshir: deploy paytida ~1 daqiqa ishlamaydi, to'liq qayta yig'ish ~3 daqiqa davom etadi.
  - "/": sarlavha endi "Tenderlarda bog'liq ishtirokchilarni avtomatik aniqlash" (savol qatori olib tashlangan).
  - Kartalar soddalashtirilgan: "Bog'liq firmalar 21% vs 1%", "Yangi juftlik 24% vs 5%". Emoji o'rniga SVG ikonkalar, xarita tezroq yuklanadi.
  - Hamma joyda **"zahira" o'rniga "2-o'rindagi firma"** deyiladi. Video yozuvlari va ovozda ham shu atamani ishlat.
  - /tarmoq: dalil panelida endi "Manbada nima bor?" va "Yana nimani tekshirish kerak?" bloklari bor (kuchli/o'rta/zaif teglari olib tashlangan). Ring/spotlight'ni shu bloklarga qo'y.
  - Mavjud sahnalardagi selektorlar o'zgargan bo'lishi mumkin. Har bir sahnani kadr bilan tekshir.

## 1. Maqsad
Demo video boshiga **~25 soniyalik kinematik animatsion "hook"** qo'sh. U Risk qanday ishlashini grafik orqali ko'rsatadi. Umumiy video **2:00 (±3 s)** bo'lsin. Muammo qismi kerak emas, uni taqdimotda og'zaki aytamiz. Video faqat **loyiha qanday ishlashi** va **eng kuchli funksiyalari**ni ko'rsatadi.

## 2. Uslub namunalari (shularga o'xshasin)
1. **"What Is GraphRAG?" (YouTube Shorts, Automaxa)** — https://youtube.com/shorts/yv-9eosbBgw
   - Qorong'i, kinematik fon.
   - Yonib turgan bilimlar grafi: ikonkali, nomli doira-nodlar, ustida yozuvi bor qirralar ("EMPLOYS", "INVESTED BY").
   - Qirralar bo'ylab yorug'lik zarrachalari oqib, "AI assistant" paneliga kiradi.
   - Tepada katta qalin oq sarlavha ("GENERATE ANSWER").
   - Kamera biroz yaqinlashadi (zoom/parallax).
2. **"Classic RAG vs Graph RAG vs Agentic RAG" (Learnbay)** — https://youtube.com/shorts/8ko8rIOrwl0
   - Toza infografika: ikonkali bloklar yuqoridan pastga strelka bilan ulangan va birma-bir paydo bo'ladi.

## 3. Kirish animatsiyasi — sahnama-sahna (≈25 s)
Fon: to'q ko'k → deyarli qora (#0b1d5c → #050a1f), mayda nuqtali to'r va yengil bokeh. Ranglar ilova palitrasidan:
- ko'k #2f6bff
- teal #10b8a6
- amber #ffa425
- coral #ff5640 (faqat "bog'lanish topildi" uchun)

Shriftlar: Manrope (sarlavha), Inter (matn). Har bitda tepada **katta qalin sarlavha** chiqadi. Sarlavhalar **yangi o'zbek alifbosida** (ö ğ ş ç).

| # | Vaqt | Sarlavha | Ekranda nima bo'ladi |
|---|---|---|---|
| 1 | 0–4 s | **YANGI BAYONNOMA** | Markazda "Lot · bayonnoma" nodi yonib chiqadi (hujjat ikonkasi). Undan ikki nod sakrab chiqadi: **"Firma A — ğolib"** (ko'k) va **"Firma B — 2-o'rindagi"** (amber) |
| 2 | 4–10 s | **REYESTRNI TEKŞIRADI** | Atrofda reyestr nodlari paydo bo'ladi: **Manzil, Ta'sisçi, Rahbar, Telefon** (ikonkali). Ikkala firmadan ularga ingichka qirralar chiziladi |
| 3 | 10–15 s | **BOĞLANIŞNI TOPADI** | Umumiy qirralar coral rangda yonadi, ustida **"BIR MANZIL"** va **"BIR TA'SISÇI"** yozuvlari. A–B orasida pulsatsiyalanuvchi coral aloqa paydo bo'ladi. Yorug'lik zarrachalari qirralar bo'ylab o'ngdagi **"Risk AI agent"** paneliga oqadi |
| 4 | 15–20 s | **BALL VA SABAB** | Panelda halqa hisoblagich 0 dan **78/100** gacha chiqadi. Ostida bitta sabab qatori: "Ğolib va 2-o'rindagi firma bir manzilda" va **"VM-653"** belgisi |
| 5 | 20–25 s | **INSPEKTOR NAVBATIGA** | Lot kartochkasi kichrayib "Inspektor navbati" ro'yxatiga uchib kiradi, yorlig'i **"tekşiruvga tavsiya etiladi"**. Oxirida 2-uslubdagi infografika polosasi bir soniya ko'rinadi: **Bayonnoma → Soliştiriş → Navbat**. So'ng ilova sahnasiga crossfade |

Harakat: easing (ease-out), nodlarda yengil "nafas olish" (scale 1→1.04), zarrachalarda trail effekti, butun sahna davomida sekin kamera zoom (1.0→1.08).

## 4. Ovoz (Gemini TTS)
- `scripts/tts_gemini.py` ni qayta ishlat: model `gemini-3.8-flash-tts`, ovoz "Kore" (foydalanuvchi tanlagan), natija kesh qilinadi.
- **Ko'pi bilan 1–2 ta yangi TTS so'rovi** (kvota kam).
- TTS matni **standart lotin**da bo'lsin (o', g', sh, ch), chunki shunda talaffuz to'g'ri chiqadi. Ekrandagi yozuvlar esa yangi alifboda.
- Matn (bitlarga moslab qisqartirsa bo'ladi, lekin yangi da'vo yoki raqam qo'shma):
  > "Har bir yangi bayonnoma chiqishi bilan Risk agenti ishga tushadi. G'olibni ikkinchi o'rindagi firma bilan ochiq reyestrda tekshiradi: manzil, ta'sischi, rahbar, telefon. Bog'lanish topilsa, lotga ball va sabab beriladi — VM-653 bandi bilan. Lot inspektor navbatiga tushadi: tekshiruvga tavsiya etiladi."
- Animatsiya bitlarini nutqning haqiqiy vaqtiga moslash: avval TTS'ni yarat, uzunligini o'lcha, keyin bit vaqtlarini shunga qarab taqsimla.
- Model ba'zan ko'rsatma qismini ham ovoz chiqarib o'qib yuboradi. Uni avtomatik kesish skriptda bor, ishlat.

## 5. Texnik yondashuv
- Animatsiyani **HTML + SVG/Canvas + JS** da yoz. Har bir kadr bitta vaqt parametri `t` (soniya) bilan chiziladi, ya'ni deterministik.
- **Playwright** (`channel="chrome"`) bilan **kadrma-kadr** yoz: 25 fps, 1920×1080, har kadrda `render(t)` → screenshot. Shunda zarrachalar silliq chiqadi, kadr tushib qolmaydi.
- Kadrlarni ffmpeg bilan yig'. ffmpeg: `imageio_ffmpeg.get_ffmpeg_exe()`. Format H.264 yuv420p, AAC 48 kHz, loudnorm ≈ -16 LUFS.
- Kodni `scripts/demo_intro_anim.py` (yangi fayl) qilib yoz, `demo_video_pro.py` ga esa yangi "intro" sahnasi sifatida ula.
- Videoni 2:00 ga sig'dirish uchun mavjud sahnalarni jami **~10–14 s** qisqartir. Faqat to'xtash joylarini qisqartir, asosiy funksiyalarni olib tashlama. Har sahnada nutq o'z sahnasi ichida boshlanib, shu sahna ichida tugashi shart.

## 6. Qat'iy qoidalar
- Firmalar faqat **"Firma A / Firma B"** bo'lib ko'rinsin. Haqiqiy kompaniya, YTT yoki mansabdor shaxs ismi chiqmasin.
- Yangi raqam o'ylab topma. Ko'rsatiladigan yagona raqam — **78/100**, bu ilovadagi haqiqiy lot.
- **"66% vs 19%" hech qayerda chiqmasin.** Bu raqam xato topildi: unda ikki xil maxraj aralashib ketgan. Eski videoning bosh sahifa kadrida u ko'rinadi, shuning uchun "/" sahnasini albatta qayta yoz. Ikki signal birgalikda kerak bo'lsa, to'g'ri raqam: 37,5% vs 6,3% (112 jurnalist holati vs 96 o'xshash nazorat lot).
- "Qonunbuzarlik aniqlandi", "kartel", "aybdor" so'zlarini ishlatma. Faqat **"tekşiruvga tavsiya etiladi"**, qarorni inson qiladi.
- Ovozda yoki ekranda mahsulot LLM ishlatadi degan gap bo'lmasin. Mahsulot lokal ishlaydi, LLM yo'q; Gemini faqat shu video ovozi uchun ishlatiladi.
- Gemini kaliti `docs/gemini_api.md` da turadi (gitignored). Uni faqat `x-goog-api-key` header'ida yubor. Hech qachon chop etma, log qilma, commit qilma.

## 7. Natija va tekshiruv
1. Yangi videoni yozishdan oldin hozirgi `Risk_demo_pro.mp4` ni `Risk_demo_pro_v3.mp4` nomi bilan saqla, agar u hali yo'q bo'lsa.
2. Yangi videoni `docs/friend_app/final/Risk_demo_pro.mp4` ga yoz: 1920×1080, uzunligi ≈2:00.
3. Kamida 8 ta kadrni tekshir, shu jumladan har bir animatsiya biti. Sarlavhalar o'qiladigan bo'lsin, nodlar ekrandan chiqib ketmasin, coral faqat bog'lanishda ishlatilsin.
4. Ovoz va tasvir sinxron bo'lsin.
5. Commit'ga faqat skriptlarni qo'sh: audio kesh, video, kalit kirmasin. `git diff --cached` da kalit yo'qligini tekshir, keyin push qil.
6. Hisobot ber:
   - umumiy uzunlik;
   - har bir sahna vaqti;
   - TTS so'rovlari soni;
   - commit hash;
   - ishlatilgan kadrlar ro'yxati.
