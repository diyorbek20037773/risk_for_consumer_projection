# Risk

**Davlat xaridlarida til biriktirish (kartel) va affillanganlik signallarini shartnoma imzolanmasdan oldin topuvchi tushuntiriladigan AI-skrining tizimi.**

Jamoa **NeoTech** · AI Competition & Consumer Protection Challenge 2026 · Yo'nalish AI-10 "Tenderlarda til biriktirishni aniqlash".

> Risk **ayblamaydi**: u faqat "tekshiruvga tavsiya etiladi" degan xavf signalini beradi. Yakuniy qarorni inson — vakolatli organ — qabul qiladi.

🎬 **Demo video:** _[oraliq nazoratdan keyin qo'shiladi]_ · 🖥️ **Loyiha holati (MVP):** ilovada `/holat` sahifasi

## Muammo → yechim
- **Muammo.** 2025-yilda 16 135 ta xaridda 28 304 ta raqobatga zid harakat aniqlangan, lekin asosan shikoyatdan keyin — shartnoma imzolangandan so'ng (manba: `docs/sources.md`).
- **Yechim.** Risk har bir tugagan savdoni ochiq ma'lumot asosida avtomatik tekshiradi va **shartnoma tuzilgunga qadar** 100 ballik xavf balli, qizil/yashil daraja, oddiy tildagi sabablar va "nimani tekshirish kerak" ro'yxatini beradi.
- **Huquqiy asos.** Vazirlar Mahkamasining 01.12.2026 dagi 653-son qarori (VM-653): 5-band — AI asosida avtomatik tahlil modullari; 4-band — idoralar tizimlarini 3 oyda integratsiya qilish.

## Modullar

| Modul | Vazifa | Stack |
|---|---|---|
| Yig'ish | etender bitimlari (91 494), bayonnoma PDF'lari (1 065 lot, 2 775 taklif), xarid.icppa.uz (81 698 lot), ochiq reyestr (1 649 firma) | Python, polite scraper (pauza, kesh, User-Agent) |
| Signallar (feature'lar) | 23 ta xavf indikatori — faqat oldingi kunlar ma'lumotidan | pandas, DuckDB/Parquet |
| 100 ballik ball | indikator balli = 100 × og'irlik ÷ Σ og'irlik; og'irliklar ma'lumotdan (placebo testi, Mantel–Haenszel, tashqi benchmark) | `ml/engine_v2.py` |
| Qizil qoida | kamida 2 ta ball beruvchi indikator **va** kunlik navbatga sig'ish (10 inspektor × 8 lot) | `ml/engine_v2.py` |
| PU learning | "kimni birinchi tekshirish" tartibi (aybdorni emas) | CatBoost + SHAP |
| Tarmoq | firmalar guruhlari, rad etish → zaxira g'olib halqalari | NetworkX (Louvain, PageRank) |
| Benchmark | chet el sud tasdiqlagan kartellarida 5 ML model + qoida + IsolationForest | scikit-learn, LightGBM, XGBoost, CatBoost |
| Dashboard | Nazorat navbati, lot kartochkasi, komissiya kabineti, tarmoq, xarita, EDA, ssenariy, loyiha holati | FastAPI + React/TypeScript, uz/ru/en |
| Maxfiylik | YTT niqoblash, komissiya ismlari ko'rsatilmaydi, ochiq ma'lumot | `api/masking.py` |

## Hozirgi natijalar (halol)

| Ko'rsatkich | Qiymat |
|---|---|
| Baholangan lotlar | 88 945 |
| Qizil (tekshiruvga tavsiya) | 4 214 (4,7%) |
| Shartnomagacha qizil | 141 |
| Benchmark, bir davlat ichida (CatBoost/LightGBM) | PR-AUC 0,74 (tasodifiy 0,41) |
| Benchmark, boshqa davlatda test | oddiy narx qoidasi 0,59 > eng yaxshi ML 0,55 |
| PU learning (CatBoost) | PR-AUC 0,34 (tasodifiy 0,20) |
| Real fosh qilingan 115 lot | 3 tasi qizil — affillanganlik (ta'sischi, manzil, telefon) hozircha ko'rinmaydi |
| SINTETIK integratsiya ssenariysi (o'rtacha yashirinish) | PR-AUC 0,03 → 0,82 (real aniqlik emas) |

Batafsil: [docs/model_v2.md](docs/model_v2.md), [docs/benchmark.md](docs/benchmark.md), [docs/synthetic_integration.md](docs/synthetic_integration.md).

## Lokal ishga tushirish

```bash
docker compose up --build          # web http://localhost:8080 · api http://localhost:8000
```

Ishlab chiqish rejimi:
```bash
python -m venv .venv && source .venv/Scripts/activate     # Windows Git Bash
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
cd web && npm install && npm run dev                      # http://localhost:5173
```

Ma'lumotni qayta hisoblash: `bash scripts/rebuild_all.sh` (to'liq buyruqlar ro'yxati — `CLAUDE.md`). Internetsiz demo `data/demo/` dagi niqoblangan nusxada ishlaydi.

## API endpoint'lar (asosiylari)

| Method | Path | Javob |
|---|---|---|
| GET | `/api/health` | holat, yuklangan fayllar |
| GET | `/api/totals` · `/api/stats/overview` | asosiy ko'rsatkichlar |
| GET | `/api/lots` · `/api/lots/{trade_id}` | lotlar ro'yxati (filtrlar) · lot kartochkasi: ball, indikatorlar, sabablar, tekshiruv qadamlari |
| GET | `/api/nazorat` | qo'mitaning kunlik navbati (sig'imga bog'langan) |
| GET/POST | `/api/review…` | inspektor qarorlari va jurnal |
| GET/POST | `/api/komissiya/…` | komissiya kabineti va ovozdan oldingi hisobot |
| GET | `/api/report/{trade_id}.pdf` · `/api/export/lots.csv` | qo'mitaga PDF · CSV eksport |
| GET | `/api/graph` | firmalar tarmog'i |
| GET | `/api/model/indicators` | 100 ballik indikatorlar jadvali |
| GET | `/api/scenario/integration` | SINTETIK integratsiya ssenariysi |
| GET | `/api/status` | loyiha holati (MVP): ma'lumot, EDA, feature'lar, split, metrikalar, chegara, qolgan ishlar |

## Texnologiyalar
- **Backend:** FastAPI, DuckDB, Parquet
- **ML:** pandas, scikit-learn, LightGBM, XGBoost, CatBoost, SHAP, NetworkX, SciPy
- **Frontend:** Vite, React, TypeScript, Tailwind, Recharts, react-force-graph, Leaflet
- **Deploy:** Docker Compose (api + nginx web), oflayn demo nusxa

## Hujjatlar
[Arxitektura](docs/architecture.md) · [Model v2](docs/model_v2.md) · [Benchmark](docs/benchmark.md) · [Integratsiyalar](docs/integrations.md) · [Sintetik ssenariy](docs/synthetic_integration.md) · [VM-653 moslik](docs/vm653_mapping.md) · [Joriy etish rejasi](docs/rollout_uz.md) · [Manbalar](docs/sources.md) · [Oraliq nazorat nutqi](SPEECH.md) · [Ma'lumotnoma PDF](docs/Risk_loyiha_tushuntirish.pdf)

## Jamoa
| Ism | Rol |
|---|---|
| Musayev Eldor | PM / kapitan — demo ssenariysi, pitch, ustuvorliklar |
| Ubaydullayev G'iyosiddin | ML muhandis — skrining modeli, XAI |
| Ibragimov Diyorbek | DevOps / Full stack — skreper infratuzilmasi, Docker, deploy |

## Litsenziya
MIT
