"""Build the Uzbek reference PDF "where AI is used in Risk": docs/Risk_SI_malumotnoma.pdf

  python scripts/make_ai_malumotnoma.py

Numbers come from data/processed (totals.json, status.json, placebo_results.json, entry_effect.json,
synthetic_integration.json) and the agent feed (data/agent/agent_cases.json) at build time.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import make_malumotnoma as M  # noqa: E402  (fonts, styles, table helpers)

P = ROOT / "data" / "processed"
T = json.loads((P / "totals.json").read_text(encoding="utf-8"))
ST = json.loads((P / "status.json").read_text(encoding="utf-8"))
SY = json.loads((P / "synthetic_integration.json").read_text(encoding="utf-8"))["results"]
AG = ROOT / "data" / "agent" / "agent_cases.json"
AGC = json.loads(AG.read_text(encoding="utf-8"))["cases"] if AG.exists() else []
p, table, bullets, n = M.p, M.table, M.bullets, M.n
H1, H2, B, SM, BOX = M.H1, M.H2, M.B, M.SM, M.BOX
f3 = lambda x: f"{x:.3f}".replace(".", ",")
f2 = lambda x: f"{x:.2f}".replace(".", ",")


def footer(c, doc):
    c.saveState()
    c.setFont("DV", 7.5)
    c.setFillColor(M.MUTED)
    c.drawString(18 * mm, 10 * mm, "Risk — NeoTech · SI yechimlari ma'lumotnomasi (03.12.2026). Xavf signallari, ayblov emas.")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"{doc.page}")
    c.restoreState()


def component(title, rows, W):
    data = [["", ""]] + [[k, v] for k, v in rows]
    t = table(data[1:], [W * 0.22, W * 0.78], header=False)
    return KeepTogether([p(title, H2), t, Spacer(1, 4)])


def build() -> Path:
    W = A4[0] - 36 * mm
    s = []
    k = ST["kpi"][0]
    # ---------------------------------------------------------------- cover
    s += [Spacer(1, 40 * mm),
          p("Risk", M.ParagraphStyle("T", parent=H1, fontSize=34, leading=40)),
          p("Sun'iy intellekt yechimlari qayerda va nima uchun ishlatiladi", M.ParagraphStyle("T2", parent=H1, fontSize=18, leading=24)),
          Spacer(1, 6 * mm),
          p("Ma'lumotnoma · oraliq nazorat uchun · jamoa NeoTech · AI Competition &amp; Consumer Protection Challenge 2026, AI-10"),
          p("Davlat xaridlarida til biriktirish va affillanganlik signallarini shartnoma imzolanmasdan oldin topish."),
          Spacer(1, 10 * mm),
          p("<b>Asosiy qoida.</b> Tizim hech kimni ayblamaydi — u faqat \"tekshiruvga tavsiya etiladi\" degan xavf signalini beradi. "
            "Yakuniy qarorni inson — vakolatli organ — qabul qiladi. Barcha hisob-kitoblar lokal serverda; tashqi AI API va LLM ishlatilmaydi.", BOX),
          PageBreak()]

    # ---------------------------------------------------------------- 1 map
    s += [p("1. SI xaritasi: tizimning qaysi qismida qaysi yechim", H1),
          table([["Bosqich (qayerda)", "SI yechimi", "Algoritm / usul", "Natija"],
                 ["Bayonnoma o'qish", "Hujjatdan tuzilgan ma'lumot ajratish", "pdfplumber jadval ajratish + qoidaviy jadval tasnifi (OCR shart emas)",
                  f"{n(T['protocols_total'])}+ bayonnoma, 100% o'qildi"],
                 ["Firma va manzilni moslash", "Entity resolution", "Transliteratsiya, manzil normallash (\"2\" = \"2A\"), ko'cha nomi yaqinligi, tuzli SHA-256 xesh",
                  "1 686 firma reyestri, ismlar ochiq saqlanmaydi"],
                 ["Xavf indikatorlari", "Skrining (OECD bid-rigging screens)", "23 ta qoidaviy indikator, faqat oldingi kunlar ma'lumoti", "har bir lot uchun sabablar"],
                 ["Og'irliklarni o'rganish", "Label'siz statistik o'rganish", "Placebo (permutatsiya) testi, Mantel–Haenszel, klaster bo'yicha kichraytirish",
                  "100 ballik indikator ballari"],
                 ["Qizil / navbat", "Qaror qoidasi", "≥ 500 mln so'm + ≥ 2 indikator + kunlik sig'im (10 × 8)",
                  f"{n(T['red_total'])} qizil, {n(T['pre_contract_red'])} shartnomagacha"],
                 ["\"Kimni birinchi tekshirish\"", "PU learning (yarim nazoratli ML)", "Elkan–Noto + CatBoost + SHAP", "PR-AUC 0,34 (tasodifiy 0,20)"],
                 ["Tarmoq va guruhlar", "Graf tahlili", "Louvain, PageRank, betweenness, tsikl qidirish", "30 907 tugun, 595 guruh, rad etish halqalari"],
                 ["Affillanganlik", "Reyestr bog'lanishi", "G'olib↔zaxira solishtirish, case-control test, Wilson oralig'i", "real ishlarda 21%, oddiy lotlarda 1%"],
                 ["Avtomatik tekshiruv", "AI agent", "Kuzatish → o'qish → reyestr → solishtirish → ball → navbat (replay / live)",
                  f"{len(AGC)} lot oxirgi yugurishda"],
                 ["Tushuntirish (XAI)", "Sabab + tekshirish qadami", "Shablonli matn, SHAP, VM-653 moslik", "har bir ball tushuntirilgan"],
                 ["Benchmark", "Modellarni solishtirish", "6 model + qoida, guruhlangan CV va boshqa davlatda test", "PR-AUC 0,74 (bir davlat ichida)"],
                 ["Iqtisodiy baho", "Raqobat effekti", "Fixed-effects regressiya + bootstrap", "+1 ishtirokchi → narx +3,4 p.p. ko'proq tushadi"],
                 ["Integratsiya ssenariysi", "Simulyatsiya (SINTETIK)", "Sun'iy yopiq ma'lumot qatlami + logistik regressiya", "PR-AUC 0,03 → 0,68 / 0,82 (taxmin)"]],
                [W * 0.18, W * 0.22, W * 0.36, W * 0.24]),
          p("2. Ishlash zanjiri (AI agent bir lotni qanday tekshiradi)", H1),
          *bullets(["<b>Kuzatish:</b> etender'da holati \"bayonnoma shakllantirilgan\" (shartnoma hali imzolanmagan), boshlang'ich narxi ≥ 500 mln so'm lot.",
                    "<b>O'qish:</b> bayonnoma PDF → ishtirokchilar, narxlar, ballar, topshirish vaqti, g'olib va zaxira g'olib STIR.",
                    "<b>Reyestr:</b> g'olib va zaxira g'olibning orginfo.uz sahifalari → ta'sischi, rahbar, manzil, telefon, email (ismlar xeshlanadi).",
                    "<b>Solishtirish:</b> bir uy manzili, umumiy ta'sischi/rahbar, kesishgan rol, egalik zanjiri, telefon, email, ro'yxatdan o'tish sanalari.",
                    "<b>Xatti-harakat:</b> narx boshlang'ichga yaqinligi, juftlik tarixi, rad etish halqasi, paket ichidagi qopqoq.",
                    "<b>Ball:</b> 100 ballik indikator tizimi + reyestr bog'lanishi; kamida 2 indikator bo'lsa — navbatga.",
                    "<b>Dalil kartochkasi:</b> nima topildi, manba, nimani tekshirish kerak, VM-653 bandi.",
                    "<b>Inson qarori:</b> inspektor \"tekshiruvga o'tkazish\" yoki \"asossiz\" deydi — bu keyingi o'qitish uchun label."]),
          p("Bir lot ≈ 15–20 soniya (asosan saytlarga yuklama bermaslik uchun pauzalar); kuniga ~16 ta katta lot. "
            "Server sekinlashsa agent o'zi to'xtaydi; demo \"qayta o'ynatish\" rejimida (keshdagi lotlar, saytlarga yuklama yo'q).", SM),
          PageBreak()]

    # ---------------------------------------------------------------- 3 components
    s += [p("3. Har bir SI komponenti batafsil", H1)]
    comps = [
        ("3.1. Bayonnomani o'qish (hujjatdan ma'lumot ajratish)", [
            ("Qayerda", "Agentning \"o'qish\" qadami; lot kartochkasidagi takliflar grafigi, vaqt chizig'i, juftlik tarixi"),
            ("Algoritm", "pdfplumber bilan matn va jadvallar; sarlavhaga qarab jadval turini aniqlash (malaka, texnik ball, narx, yakuniy, ovoz); sahifadan sahifaga davom etgan jadvallarni birlashtirish"),
            ("Kirish → chiqish", "PDF → 7 ta jadval: takliflar, malaka, texnik ballar, tovar qatorlari, lot, komissiya (anonim), holat"),
            ("Nega", "Etender bayonnomalari raqamli PDF (matn qatlami bor) — OCR kerak emas, aniq va tez. Skaner PDF chiqsa, Tesseract OCR zaxira"),
            ("Natija", "1 107 / 1 107 PDF o'qildi (100%)")]),
        ("3.2. Firma, shaxs va manzilni moslash (entity resolution)", [
            ("Qayerda", "Reyestr bog'lanishi, tarmoq, juftlik tarixi"),
            ("Algoritm", "Kirill → lotin transliteratsiya; manzil normallash (\"ko'chasi/ул.\" → bitta shakl, \"2-A\" → \"2a\", uy darajasi \"2\" = \"2A\"); ko'cha nomlari fonetik yaqinligi (5 harf); shaxs kaliti (so'zlar tartiblangan, \"o'g'li/qizi\"siz) → tuzli SHA-256"),
            ("Nega", "Bir firma va manzil turlicha yoziladi; shaxsiy ma'lumotni ochiq saqlamasdan solishtirish kerak"),
            ("Natija", "Ikki sessiya bir xil qoidalarni ishlatadi → natijalar solishtiriladi")]),
        ("3.3. Xavf indikatorlari (skrining)", [
            ("Qayerda", "Har bir lot balli, lot kartochkasidagi \"asosiy sabablar\""),
            ("Algoritm", "23 ta qoida: kam raqobat va narx tushmagan, g'olib narxni tushirmaydi, soxta taklif juftligi, rad etish zanjiri/halqasi, yagona ishtirokchi, qisqa vaqt farqi, komissiya konsentratsiyasi, bog'langan buyurtmachi va h.k."),
            ("Muhim tamoyil", "Har bir tarix belgisi faqat lot sanasidan OLDINGI kunlar ma'lumotidan hisoblanadi (kelajak ma'lumoti aralashmaydi)"),
            ("Nega", "Label yo'q joyda ishlaydi, har biri tushuntiriladi va VM-653 ning 25 indikatoriga bog'lanadi; benchmark yangi bozorda oddiy skrining ML'dan ishonchliroq ekanini ko'rsatdi")]),
        ("3.4. Og'irliklarni ma'lumotdan o'rganish (label'siz)", [
            ("Placebo testi", "Firmalar lotlar orasida 200 marta tasodifiy aralashtiriladi (buyurtmachi turi × takliflar soni × oy ichida). Signal tasodifdagidan ko'p yonsa — haqiqiy naqsh. Natija: soxta taklif juftligi tasdiqlandi; \"bezak taklif\" tasodifdan farqsiz → 0 og'irlik"),
            ("Mantel–Haenszel", "Qatlamlar (buyurtmachi turi × lot hajmi) ichida signal va \"raqobatsiz natija\" bog'liqligi — aralashtiruvchi omillarni nazorat qiladi"),
            ("Kichraytirish", "Og'irlik × m/(m+30), m — signal yongan MUSTAQIL buyurtmachilar soni: bitta buyurtmachining 90 loti bitta dalil"),
            ("Natija", "Ball = 100 × og'irlik ÷ Σ og'irlik; qo'lda qo'yilgan raqam yo'q")]),
        ("3.5. PU learning — \"kimni birinchi tekshirish\"", [
            ("Qayerda", "Nazorat navbatida \"AI\" belgili qatorlar (tartib uchun)"),
            ("Algoritm", "Elkan–Noto PU learning: P = oldingi savdolarda kelishuv belgisi bor 206 lot, U = qolgan 835; klassifikator CatBoost; SHAP bilan har bir natija tushuntiriladi; StratifiedGroupKFold (buyurtmachi bo'yicha)"),
            ("Nega", "Faqat ba'zi musbatlar ma'lum, qolgani noma'lum — oddiy klassifikatsiya noto'g'ri. CatBoost kichik va aralash ma'lumotda kuchli"),
            ("Natija", "PR-AUC 0,342 (tasodifiy 0,198), ROC-AUC 0,629. Eng muhim belgilar: texnik ballar farqi, takliflar orasidagi vaqt, yutqazgan narxning boshlang'ichga yaqinligi"),
            ("Cheklov", "Faqat tartib beradi, qizil/yashilni belgilamaydi va \"kim aybdor\" demaydi")]),
        ("3.6. Tarmoq va guruhlar tahlili", [
            ("Qayerda", "Tarmoq sahifasi, firma profili, guruhlar (halqalar)"),
            ("Algoritm", "Graf: yetkazib beruvchi, buyurtmachi, tovar toifasi, hudud; bog'lanishlar — shartnoma, birga qatnashish, lot topshirish. Louvain (jamoalar), PageRank (markaziylik), betweenness (vositachilar), 2 tomonlama juftlik va 3–4 firmali yopiq halqa (tsikl) qidirish"),
            ("Nega", "Kartel — guruh; bitta lotda ko'rinmaydigan naqsh ko'p lotda ko'rinadi"),
            ("Natija", "30 907 tugun, 97 497 bog'lanish, 595 guruh; rad etish zanjirlari: 2 211 lot, 158 takroriy juftlik")]),
        ("3.7. Reyestr bog'lanishi (affillanganlik) — eng kuchli signal", [
            ("Qayerda", "Agentning \"solishtirish\" qadami; lot kartochkasidagi \"Bog'liqlik\" oilasi"),
            ("Algoritm", "G'olib va zaxira g'olib: bir uy manzili, umumiy ta'sischi, bir rahbar, kesishgan rol, egalik zanjiri, telefon, email; qo'shimcha: 30 kun ichida ro'yxatdan o'tish, yangi g'olib"),
            ("Tekshiruv", "Case-control: jurnalistlar fosh qilgan 112 lot va o'xshash 96 nazorat loti; Wilson 95% oralig'i"),
            ("Natija", "Real ishlarda 21% (15–30%), nazoratda 1% (0–6%) — ~20 baravar; 270 ta katta lotning umumiy to'plamida 0,74%"),
            ("Nega", "Jurnalistlar va qo'mita topgan real ishlarning ko'pi aynan affillanganlik; narx signallarini chetlab o'tish oson, reyestr bog'lanishini yashirish qiyin")]),
        ("3.8. AI agent", [
            ("Qayerda", "Do'stimiz ilovasidagi \"Agent jurnali\" va inspektor navbati (\"Agent\" belgisi)"),
            ("Algoritm", "Quvur: kuzatish → o'qish → reyestr → solishtirish → ball → navbat; har qadam vaqt bilan jurnalga yoziladi; latency guard (server sekinlashsa to'xtash); replay rejimi"),
            ("Nega", "Jurnalist qo'lda qiladigan ishni har kuni, barcha katta lotlar uchun avtomatik bajarish"),
            ("Natija", (f"Oxirgi yugurish: {len(AGC)} lot, {sum(bool(c['links'].get('any_link')) for c in AGC)} tasida reyestr bog'lanishi, "
                        f"{sum(c['status'] == 'agent_recommended' for c in AGC)} tasi tekshiruvga tavsiya") if AGC else "—")]),
        ("3.9. Tushuntirish qatlami (XAI)", [
            ("Qayerda", "Lot kartochkasi, qo'mita va komissiya PDF hisobotlari"),
            ("Usul", "Har bir indikator: \"+N ball\", oddiy tildagi sabab, \"nimani tekshirish kerak\", VM-653 bandi; PU uchun SHAP; komissiyaga faqat ochiq faktlar, ball ko'rsatilmaydi"),
            ("Nega", "Qonun va inspektor uchun \"qora quti\" yaroqsiz; VM-653 indikatorlariga to'g'ridan-to'g'ri bog'lanadi")]),
        ("3.10. Iqtisodiy baho va sintetik ssenariy", [
            ("Raqobat effekti", "Fixed-effects regressiya (buyurtmachi + oy) va bootstrap: +1 ishtirokchi narxni +3,4 p.p. ko'proq tushiradi; 2 → 4+ ishtirokchi: +11,4 p.p. (taxmin, isbot emas)"),
            ("Integratsiya ssenariysi", f"SINTETIK yopiq ma'lumot qatlami (taxalluslar bilan) + logistik regressiya: o'rtacha yashirinishda PR-AUC "
                                       f"{f2(SY['o\'rta']['faqat_ochiq_data']['pr_auc']['mean'])} → {f2(SY['o\'rta']['minimal_4']['pr_auc']['mean'])} (minimal 4) → "
                                       f"{f2(SY['o\'rta']['integratsiya_bilan']['pr_auc']['mean'])} (barchasi). Real aniqlik emas — qaysi integratsiya ko'proq foyda berishini ko'rsatadi")]),
    ]
    for title, rows in comps:
        s.append(component(title, rows, W))
    s.append(Spacer(1, 6 * mm))

    # ---------------------------------------------------------------- 4 benchmark
    mods = ST["models"]
    pick = lambda ds, sv: sorted([m for m in mods if m["toplam"] == ds and m["sinov"] == sv], key=lambda m: -m["pr_auc"])
    s += [p("4. Benchmark nima?", H1),
          p("<b>Benchmark</b> — bir nechta usulni <b>bir xil, javobi oldindan ma'lum (labelli) ma'lumotda, bir xil qoidalar bilan</b> sinab, "
            "qaysi biri yaxshiroq ishlashini va undan qanday aniqlik kutish mumkinligini o'lchash. Bu imtihonga o'xshaydi: hamma bir xil savollarga "
            "javob beradi, javoblar kalitda bor, ball bir xil mezon bilan qo'yiladi."),
          p("Nega bizga kerak: O'zbekistonda \"bu lot kartel edi\" degan ochiq label yo'q. Shuning uchun usullarimizni sud yoki raqobat organi "
            "<b>tasdiqlagan</b> chet el kartellarida sinadik — qaysi yondashuv haqiqiy kartellarni topishini bilish uchun.", B),
          p("Benchmark qanday qurilgan", H2),
          table([["Qism", "Bizda"],
                 ["Ma'lumot (label bilan)", "Imhof &amp; Wallimann: 23 793 qator, Yaponiya, Shveytsariya, Italiya (taklif darajasi). "
                                            "GTI: 15 616 shartnoma, 7 Yevropa davlati, 73 kartel ishi (lot darajasi)"],
                 ["Sinovdagi usullar", "LogisticRegression, RandomForest, LightGBM, XGBoost, CatBoost, IsolationForest va oddiy qoida (takliflar tarqoqligi)"],
                 ["Bo'linish", "Guruhlangan 5-fold CV (bitta kartel ham train, ham testda bo'lmaydi) va LOCO — bir davlatda o'qitib, boshqasida test"],
                 ["Metrika", "PR-AUC (asosiy), ROC-AUC, precision, recall, F1, FPR, precision@10%; tasodifiy daraja bilan solishtiriladi"],
                 ["Ikki rejim", "FULL — barcha belgilar; TRANSFER — faqat O'zbekiston bayonnomalaridan hisoblanadigan belgilar"]],
                [W * 0.25, W * 0.75])]
    for ds, sv, base, note in (("Imhof FULL", "guruhlangan 5-fold CV", "0,405", "bir davlat ichida"),
                               ("Imhof FULL", "boshqa davlat (LOCO)", "0,252", "boshqa davlatda"),
                               ("Imhof TRANSFER", "boshqa davlat (LOCO)", "0,252", "faqat UZ'da bor belgilar, boshqa davlatda")):
        rows = [["Model", "PR-AUC", "ROC-AUC", "Precision", "Recall", "Precision@10%"]]
        rows += [[m["model"], f3(m["pr_auc"]), f3(m["roc_auc"]), f3(m["precision"]), f3(m["recall"]), f3(m["precision_at_10"])]
                 for m in pick(ds, sv)]
        s += [p(f"{ds} — {note} (tasodifiy PR-AUC = {base})", H2), table(rows, [W * 0.30] + [W * 0.14] * 5)]
    s += [p("Benchmark xulosasi", H2),
          *bullets(["Bir davlat ichida ML kuchli: PR-AUC ~0,74 (tasodifiy 0,41) — narx naqshlari haqiqiy kartellarni topadi.",
                    "Boshqa davlatda testda <b>oddiy qoida (0,59) eng yaxshi ML'dan (0,55) yuqori</b> — ML yangi bozorga yaxshi ko'chmaydi.",
                    "IsolationForest (\"g'alati\"ni topish) tasodifiy darajada — \"g'alati\" ≠ \"kelishilgan\"; tizimdan olib tashlandi.",
                    "Chet el modelini O'zbekistonga to'g'ridan-to'g'ri qo'llab bo'lmaydi (bizda ko'pincha 2 ta taklif) — shuning uchun asosiy ball "
                    "O'zbekistonning o'z tushuntiriladigan indikatorlaridan quriladi, benchmark esa \"narx naqshi ishlaydi\" degan dalil.",
                    "O'zbekiston real ishlarida (jurnalistlar fosh qilgan lotlar) eng kuchli farqni reyestr bog'lanishi berdi: 21% vs 1%."]),
          PageBreak()]

    # ---------------------------------------------------------------- 5 metrics glossary + honest limits
    s += [p("5. Metrikalar lug'ati", H1),
          table([["Metrika", "Ma'nosi", "Misol"],
                 ["Precision", "Qizil deyilganlarning qanchasi haqiqatan muammoli", "10 ta qizildan 7 tasi haqiqiy → 0,7"],
                 ["Recall", "Haqiqiy holatlarning qanchasi topildi", "100 ta kartel lotidan 60 tasi topildi → 0,6"],
                 ["F1", "Precision va recall o'rtachasi (garmonik)", "—"],
                 ["FPR", "Oddiy lotlarning qanchasiga yolg'on signal berildi", "1% → 100 oddiy lotdan 1 tasi"],
                 ["PR-AUC", "Barcha chegaralarda precision–recall egri chizig'i ostidagi yuza; muvozanatsiz ma'lumotda asosiy metrika", "tasodifiy = musbatlar ulushi"],
                 ["ROC-AUC", "Tasodifiy musbat lot tasodifiy manfiydan yuqori baho olish ehtimoli", "0,5 tasodifiy, 1 mukammal"],
                 ["Precision@k", "Eng yuqori k% ichidagi haqiqiy holatlar ulushi — inspektor navbati uchun eng amaliy", "top-10% da 80% haqiqiy"],
                 ["Tasodifiy daraja", "Hech qanday modelsiz kutiladigan natija", "PR-AUC uchun = kartellar ulushi"]],
                [W * 0.18, W * 0.52, W * 0.30]),
          p("6. Nima AI emas — ochiq aytamiz", H1),
          *bullets(["<b>LLM va neyron tarmoq ishlatilmaydi:</b> label yo'q, natija tushuntirilishi shart, benchmark oddiy qoida yangi bozorda yaxshiroq ekanini ko'rsatdi.",
                    "<b>Tashqi AI API yo'q:</b> hammasi lokal (FastAPI + pandas + scikit-learn/CatBoost/NetworkX) — ma'lumot O'zbekistondan chiqmaydi.",
                    "<b>Sintetik raqamlar</b> faqat \"integratsiya bo'lsa nima bo'ladi\" ssenariysi, har doim \"SINTETIK\" deb belgilanadi.",
                    "<b>Real aniqlik</b> (precision/recall) qo'mitaning tasdiqlangan ishlari bilan pilotda o'lchanadi."]),
          p("7. Cheklovlar va keyingi qadamlar", H1),
          *bullets(["Reyestr bog'lanishi hozir namunaviy lotlarda (208 + 270); orginfo faqat joriy holatni ko'rsatadi, o'zgarishlar tarixi yo'q.",
                    "IP manzil va ERI imzolovchisi ochiq emas — UZEX integratsiyasi (VM-653, 4-band) kerak.",
                    "Pilot (3 oy, bitta hudud): qo'mita ishlari label → nazoratli model va real precision/recall.",
                    "Minimal 4 integratsiya: UZEX loglari, qo'mita ishlari + portal rad etish jurnali, Adliya reyestri tarixi, soliq e-faktura grafi."]),
          p("8. Kod xaritasi", H1),
          table([["Komponent", "Fayl"],
                 ["Bayonnoma o'qish", "pipeline/protocols.py"], ["Entity resolution", "pipeline/registry_norm.py"],
                 ["Indikatorlar va 100 ballik ball", "ml/engine_v2.py, ml/features.py"], ["Placebo testi", "ml/placebo.py"],
                 ["PU learning", "ml/pu_model.py"], ["Benchmark", "ml/train_benchmark.py"], ["Tarmoq", "ml/graph_build.py, ml/refusal_chains.py"],
                 ["Reyestr bog'lanishi", "scraper/registry.py, ml/registry_links.py"], ["AI agent", "agent/run.py, agent/publish.py"],
                 ["Raqobat effekti", "ml/entry_effect.py"], ["Sintetik ssenariy", "ml/synthetic_integration.py"]],
                [W * 0.40, W * 0.60]),
          Spacer(1, 4 * mm),
          p("Kod: github.com/diyorbek20037773/risk_for_consumer_projection · Batafsil: docs/model_v2.md, docs/benchmark.md, docs/integrations.md", SM)]

    out = ROOT / "docs" / "Risk_SI_malumotnoma.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Risk — SI yechimlari ma'lumotnomasi", author="NeoTech")
    doc.build(s, onFirstPage=footer, onLaterPages=footer)
    return out


if __name__ == "__main__":
    print(build())
