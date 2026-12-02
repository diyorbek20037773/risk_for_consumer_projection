"""Build the Uzbek project explainer PDF: docs/Risk_loyiha_tushuntirish.pdf

  python scripts/make_malumotnoma.py

Numbers are read from data/processed (totals.json, eda_summary.json) at build time where possible;
the rest are copied from docs/model_v2.md, docs/benchmark.md and docs/pu_model.md (2026-12-02).
"""
from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "api" / "assets" / "fonts"
pdfmetrics.registerFont(TTFont("DV", str(FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", str(FONTS / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")

BLUE = colors.HexColor("#0068E0")
INK = colors.HexColor("#2D2D2D")
MUTED = colors.HexColor("#5A5A5A")
LINE = colors.HexColor("#DEE2E6")
SOFT = colors.HexColor("#EEF4FC")
RED = colors.HexColor("#B91C1C")
GREEN = colors.HexColor("#06664C")

H1 = ParagraphStyle("H1", fontName="DVB", fontSize=17, leading=21, textColor=BLUE, spaceBefore=6, spaceAfter=8)
H2 = ParagraphStyle("H2", fontName="DVB", fontSize=12.5, leading=16, textColor=INK, spaceBefore=10, spaceAfter=5)
B = ParagraphStyle("B", fontName="DV", fontSize=10, leading=14.2, textColor=INK, alignment=TA_LEFT, spaceAfter=5)
SM = ParagraphStyle("SM", parent=B, fontSize=8.6, leading=11.6, textColor=MUTED)
CELL = ParagraphStyle("CELL", parent=B, fontSize=8.8, leading=11.6, spaceAfter=0)
CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="DVB")
BUL = ParagraphStyle("BUL", parent=B, leftIndent=12, bulletIndent=2)
BOX = ParagraphStyle("BOX", parent=B, backColor=SOFT, borderPadding=7, borderColor=LINE, borderWidth=0.6,
                     spaceBefore=6, spaceAfter=10)

P = ROOT / "data" / "processed"
T = json.loads((P / "totals.json").read_text(encoding="utf-8"))
E = json.loads((P / "eda_summary.json").read_text(encoding="utf-8"))


def n(x) -> str:
    return f"{x:,.0f}".replace(",", " ")


def pct(x, d=1) -> str:
    return f"{100 * x:.{d}f}%".replace(".", ",")


def p(t, st=B):
    return Paragraph(t, st)


def bullets(items):
    return [Paragraph(i, BUL, bulletText="•") for i in items]


def table(rows, widths, header=True, zebra=True):
    data = [[Paragraph(str(c), CELLB if (header and i == 0) else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), SOFT))
    if zebra:
        for i in range(2 if header else 1, len(rows), 2):
            st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#FAFBFC")))
    t.setStyle(TableStyle(st))
    return t


def footer(c, doc):
    c.saveState()
    c.setFont("DV", 7.5)
    c.setFillColor(MUTED)
    c.drawString(18 * mm, 10 * mm, "Risk — NeoTech · AI-10 · Ma'lumotnoma (02.12.2026). Xavf signallari, ayblov emas.")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"{doc.page}")
    c.restoreState()


def build() -> Path:
    W = A4[0] - 36 * mm
    s = []
    # ---------------------------------------------------------------- cover
    s += [Spacer(1, 30 * mm), p("Risk", ParagraphStyle("T", parent=H1, fontSize=34, leading=40)),
          p("Davlat xaridlarida til biriktirish va affillanganlik xavfini shartnoma tuzilgunga qadar aniqlash tizimi",
            ParagraphStyle("ST", parent=H2, fontSize=14, leading=19, textColor=MUTED)),
          Spacer(1, 8 * mm),
          p("Jamoa: <b>NeoTech</b> — Musayev Eldor (PM), Ubaydullayev G'iyosiddin (ML), Diyorbek Ibragimov (DevOps)"),
          p("Hakaton: AI Competition &amp; Consumer Protection Challenge 2026, trek AI-10 \"Tenderdagi til biriktirishni aniqlash\""),
          p("Holat sanasi: 02.12.2026. Barcha raqamlar loyihadagi real ma'lumotdan yoki manbasi ko'rsatilgan hujjatdan olingan."),
          Spacer(1, 10 * mm),
          p("<b>Bu hujjat nima uchun:</b> loyihani boshidan oxirigacha oddiy tilda tushuntirish — nima qilamiz, qaysi ma'lumot bilan, "
            "qaysi AI bilan, natija qanday va cheklovlar nima. Jamoa a'zosi buni o'qib, loyihani hakamga 5 daqiqada tushuntira olishi kerak.", BOX),
          PageBreak()]

    # ---------------------------------------------------------------- 1
    s += [p("1. Loyiha bir sahifada", H1),
          p("<b>Muammo.</b> Davlat xaridlaridagi kartel va affillanganlik holatlari bugun asosan shikoyat tushgandan keyin, "
            "shartnoma allaqachon imzolangandan keyin aniqlanadi (\"posle\"). Raqobat qo'mitasining tegishli boshqarmasida 9–10 xodim ishlaydi, "
            "xaridlar esa juda ko'p."),
          p("<b>Yechim.</b> Risk har bir tugagan savdoni ochiq ma'lumot asosida avtomatik tekshiradi va <b>shartnoma tuzilgunga qadar</b> "
            "(\"до контракт\") xavf signalini beradi: 0–100 ball, <b>qizil</b> yoki <b>yashil</b> daraja, oddiy tildagi 3 ta sabab va "
            "\"nimani tekshirish kerak\" ro'yxati."),
          p("<b>Kim uchun.</b>"),
          *bullets(["<b>Raqobat qo'mitasi boshqarmasi</b> (inspektor): kunlik tekshiruv navbati, xodimlar soniga moslangan.",
                    "<b>Buyurtmachining xarid komissiyasi</b>: ishtirokchilar o'rtasidagi kelishuv belgilari va qonuniy harakatlar.",
                    "<b>Rahbariyat</b>: umumiy ko'rinish, hududlar xaritasi, tahlil."]),
          p("<b>Asosiy qoida.</b> Tizim hech kimni ayblamaydi. U \"tekshiruvga tavsiya etiladi\" deydi. Yakuniy qarorni inson — "
            "vakolatli organ — qabul qiladi.", BOX),
          p("Hozirgi natija (model v2)", H2),
          table([["Ko'rsatkich", "Qiymat"],
                 ["Baholangan savdolar (etender, 2023-05 — 2026-12)", n(T["lots_total"])],
                 ["Qizil (tekshiruvga tavsiya)", f"{n(T['red_total'])} ({pct(T['red_share'], 2)})"],
                 ["Shartnoma kutayotgan savdolar", n(T["pre_contract_total"])],
                 ["Ulardan qizil", n(T["pre_contract_red"])],
                 ["O'qilgan bayonnomalar (barcha takliflar bilan)", n(T["protocols_total"])]],
                [W * 0.65, W * 0.35]),
          p("Qizil ulushi oldindan belgilanmagan — u signallar va ularning ma'lumotdan olingan og'irliklaridan kelib chiqadi. "
            "Chegara (ball ≥ 70) vaqtinchalik: real aniqlik qo'mitaning tasdiqlangan ishlari bilan pilotda o'lchanadi.", SM),
          PageBreak()]

    # ---------------------------------------------------------------- 2
    s += [p("2. Huquqiy asos: VM-653 (01.12.2026)", H1),
          p("Vazirlar Mahkamasining 2026-yil 1-dekabrdagi 653-son qarori davlat xaridlarida manfaatlar to'qnashuvi, affillanganlik va "
            "raqobatga qarshi kelishuvlarni aniqlash tartibini tasdiqladi. Loyiha uchun eng muhim bandlar:"),
          *bullets(["<b>5-band:</b> nazorat organlari va operatorlar <b>sun'iy intellekt asosida avtomatik tahlil qiluvchi modullarni</b> ishlab chiqadi va joriy etadi.",
                    "<b>4-band:</b> xavf indikatorlarini aniqlash uchun idoralar tizimlari 3 oy ichida portalga integratsiya qilinadi.",
                    "<b>Affillanganlik</b> (ulush, rahbarlik, yaqin qarindoshlik) portal orqali avtomatik tekshiriladi; aniqlansa, taklif qabul qilinmaydi.",
                    "<b>Raqobatga qarshi kelishuvlarni</b> Raqobat qo'mitasi baholaydi, avtomatlashtirilgan tahlildan foydalanishi mumkin.",
                    "2-nizom ilovasida <b>25 ta xavf indikatori</b> bor. Risk ulardan <b>8 tasini hozir</b> (№5, 7, 9, 15–17, 25 va 8 qisman), "
                    "<b>12 tasini qo'shimcha ma'lumot bilan</b> qamrab oladi; 3 tasi integratsiya talab qiladi, 2 tasi qamrab olinmagan."]),
          p("<b>Ma'nosi:</b> portal affillanganlikni (yopiq reyestrlar) tekshiradi; Risk esa qarorda sanalgan, lekin aniqlash usuli berilmagan "
            "<b>kelishuv xatti-harakatini</b> — soxta taklif (№9), shartnomadan bosh tortish zanjirlari (№25), avvalgi savdolardagi ketma-ketlik (17-d) — "
            "aniqlaydi. Risk 5-band talabini bugun bajaruvchi prototip.", BOX),
          p("3. Muammo: raqamlar (manbalari bilan)", H1),
          table([["Fakt", "Manba"],
                 ["23 mingdan ortiq davlat xaridi tekshirilgan, ulardan 16 135 tasida 28 304 ta raqobatga zid harakat aniqlangan; "
                  "685 tasi ishtirokchilar o'rtasidagi affillanganlik, 61 tasi buyurtmachi va ishtirokchi o'rtasidagi affillanganlik, "
                  "1 145 tasi kelishilgan harakatlar.", "Raqobat qo'mitasi, anhor.uz, 10.03.2026"],
                 ["Qoraqalpog'istonda 345 ta tender tahlil qilinib, 317 tasida 842 ta qoidabuzarlik topilgan: kompaniyalar hududlarni "
                  "bo'lib olgan, ayrimlari muntazam birga qatnashib, bir xil ijrochining g'olib bo'lishiga imkon bergan.", "kursiv.media, 30.09.2026"],
                 ["PF-259 (26.12.2025): 2030-yilgacha raqobatli usullar ulushi 80%, 2026-yil 1-martdan narxlarni AI yordamida tahlil qilish.",
                  "lex.uz"],
                 ["Raqobat qo'mitasi shunday tizim uchun Jahon banki loyihasi doirasida tender e'lon qilgan: aniqlik talabi precision ≥ 90%, "
                  "recall ≥ 85% (pilotda), o'zbek va rus tili, yakuniy qarorni inson qabul qiladi.", "gov.uz (IDA 6431-UZ)"]],
                [W * 0.72, W * 0.28]),
          p("Bizning ma'lumotdagi kuzatuv: savdolarning <b>55%</b> ida atigi 2 ta ishtirokchi bor. 2 ishtirokchida narx o'rtacha "
            "<b>1,6%</b> tushadi, 8 va undan ortiq ishtirokchida esa <b>26,7%</b>. Raqobat kam joyda davlat deyarli boshlang'ich narxni to'laydi."),
          p("4. Asosiy tushunchalar", H1),
          table([["So'z", "Ma'nosi"],
                 ["<b>Kartel / til biriktirish</b>", "Mustaqil firmalarning yashirin kelishuvi: kim yutishi, qaysi narx, qaysi hudud oldindan bo'lib olinadi. "
                  "Misol: A 100 mln, B 118 mln, C 120 mln taklif beradi — B va C yutishni niyat qilmagan; keyingi safar navbat B ga keladi."],
                 ["<b>Affillanganlik</b>", "Firmalar bitta egaga yoki qarindoshlarga tegishli. Ular tashqaridan alohida ko'rinadi, lekin manfaat bitta. "
                  "Turi: ishtirokchi ↔ ishtirokchi; buyurtmachi ↔ ishtirokchi (manfaatlar to'qnashuvi)."],
                 ["Soxta taklif", "\"Raqobat bor\" ko'rinishi uchun ataylab qimmat berilgan taklif."],
                 ["Zaxira g'olib", "2-o'rindagi firma; g'olib voz kechsa, lot unga o'tadi."],
                 ["Bayonnoma", "Komissiya xulosasi: barcha takliflar narxi, ballar, yuborilgan vaqt, chetlatish sabablari, ovozlar."],
                 ["Label (y)", "To'g'ri javob: \"bu lot kartel edi / emas\". O'zbekiston ma'lumotida ochiq label yo'q."],
                 ["Feature (X)", "Model qaraydigan belgi: narx, ishtirokchilar soni, tarix."],
                 ["Lift", "Signal shubhali savdolarda oddiy savdolarga nisbatan necha marta ko'p uchrashi."],
                 ["Precision / Recall", "\"Qizil\" deyilganlarning qanchasi haqiqatan qonunbuzarlik / haqiqiy holatlarning qanchasini topdik."],
                 ["PR-AUC", "Precision va recall'ni birga baholovchi ko'rsatkich; tasodifiy daraja = kartellar ulushi."]],
                [W * 0.24, W * 0.76]),
          PageBreak()]

    # ---------------------------------------------------------------- 4
    v = E["volumes"]
    s += [p("5. Ma'lumot: qayerdan va qancha", H1),
          p("Hamma ma'lumot ochiq e'lon qilingan davlat xaridlari natijalaridan olingan. Login ishlatilmagan, so'rovlar orasida "
            "pauza qilingan, har bir javob bir marta yuklanib keshlangan."),
          table([["Manba", "Nima", "Hajm"],
                 ["etender.uzex.uz — tugagan bitimlar", "Buyurtmachi va g'olib (STIR), boshlang'ich va shartnoma summasi, ishtirokchilar soni, holati",
                  f"{n(v['etender_deals'])} ta ({n(v['etender_total_on_site'])} tadan)"],
                 ["etender.uzex.uz — bayonnoma PDF'lari", "Har bir ishtirokchining narxi, texnik va yakuniy ball, yuborilgan vaqt, chetlatish sababi, "
                  "malaka tekshiruvlari (soliq, MIB, reyestr), tovar qatorlari, komissiya ovozlari", f"{n(v['protocols'])} ta lot, {n(v['protocol_bids'])} ta taklif"],
                 ["xarid.icppa.uz — davlat xaridlari portali", "Tender, eng yaxshi taklif, auksion, kichik xarid: tovar kodi, viloyat, tuman",
                  f"{n(v['icppa_lots'])} ta lot (12 oy)"],
                 ["Ochiq reyestr (orginfo.uz)", "Yuridik shaxslarning manzili va ro'yxatdan o'tgan sanasi (yakka tadbirkorlar olinmaydi)",
                  "1 649 ta firma (shu jumladan 380 ta buyurtmachi)"],
                 ["Chet el labelli ma'lumotlari (Mendeley)", "Sud/raqobat organi tasdiqlagan kartellar: Yaponiya, Shveytsariya, Italiya; 7 ta Yevropa davlati",
                  "23 793 + 15 616 qator"]],
                [W * 0.28, W * 0.50, W * 0.22]),
          p("<b>Ochiq bo'lmagan ma'lumot</b> (JSHSHR, qarindoshlik, IP manzil, telefon aloqalari, soliq va bojxona) yig'ilmaydi. "
            "Ular tizimda integratsiya ulagichi sifatida ko'rsatiladi va qo'mita rasmiy ruxsat bilan ulaydi.", BOX),
          p("6. Tizim qanday ishlaydi", H1),
          table([["Bosqich", "Nima bo'ladi"],
                 ["1. Yig'ish", "Bitimlar ro'yxati, bayonnomalar, portal lotlari, reyestr."],
                 ["2. Tozalash", "PDF'lar jadvalga aylantiriladi (1 065 tadan 1 065 tasi, 100%)."],
                 ["3. Signallar", "Har bir savdo uchun 23 ta risk signali hisoblanadi — faqat shu kungacha bo'lgan tarix ishlatiladi."],
                 ["4. Ball", "Signallar ma'lumotdan olingan og'irliklar bilan qo'shiladi → 0–100 ball → qizil/yashil."],
                 ["5. AI navbati", "PU learning modeli \"kimni birinchi tekshirish kerak\" tartibini qo'shimcha beradi."],
                 ["6. Yo'naltirish", "Ishtirokchilar o'rtasidagi signallar → buyurtmachi komissiyasi; buyurtmachi bilan bog'liq signallar → faqat Raqobat qo'mitasi."],
                 ["7. Navbat va qaror", "Kunlik navbat = xodimlar × bir xodim kuniga tekshiradigan lot. Har bir qaror sabab bilan jurnalga yoziladi."]],
                [W * 0.22, W * 0.78]),
          PageBreak()]

    # ---------------------------------------------------------------- 6
    sig = [["Signal (oddiy tilda) · VM-653 indikatori", "Kim ko'radi", "Og'irlik", "Nimani tekshirish kerak"],
           ["\"Bezak\" taklif: yutqazgan firma oldin ham doim boshlang'ich narxga teng taklif bergan · №9", "Komissiya + qo'mita", "1,23",
            "Yutqazgan firma boshqa savdolarda yutishga harakat qilganmi"],
           ["Soxta taklif juftligi: shu juftlikda doim bir firma yutgan, ikkinchisi ≤ 5% qimmat · №9", "Komissiya + qo'mita", "1,06",
            "Ikki taklif hujjatining muallifi, shabloni, IP manzili (UZEX)"],
           ["Bog'langan buyurtmachi: g'olib buyurtmachining oldingi lotlarining 50% dan ko'pini yutgan · №8", "Faqat qo'mita", "1,06",
            "Buyurtmachi bilan shartnomalar va komissiya tarkibi"],
           ["Yangi firma g'olib: g'olib tenderdan 6 oydan kam vaqt oldin ro'yxatdan o'tgan (reyestr) · №8", "Faqat qo'mita", "1,05",
            "Yangi firmaning tajribasi va buyurtmachi bilan bog'liqligi"],
           ["Komissiya konsentratsiyasi: shu tarkibdagi komissiyaning lotlarini doim bir firma yutgan · №8", "Faqat qo'mita", "0,81",
            "Komissiya a'zolari va g'olib o'rtasida manfaatlar to'qnashuvi"],
           ["Doimiy 2-o'rin: firma bir necha bor zaxira g'olib, lekin hech qayerda yutmagan · №9", "Komissiya + qo'mita", "0,61",
            "Ikki firmaning ta'sischi va rahbarlari"],
           ["Kam raqobat va narx tushmagan / kutilganidan kam tushgan / g'olib doim narxni tushirmaydi · №7, 17-d", "Faqat qo'mita",
            "0,50 har biri (ekspert)", "E'lon muddati, talablar, bozor narxi"],
           ["Ekspert bali hal qilgan: eng arzon taklif yutmagan · №5", "Faqat qo'mita", "0,39", "Texnik ballar asosliligi"],
           ["INN tarixi: firmada 3+ oldingi xavf hodisasi · 17-d", "Komissiya + qo'mita", "0,30", "Kompaniya profilidagi tarix"],
           ["Lotni bir-biriga o'tkazish (rad etish → zaxira g'olib) · №25", "Komissiya + qo'mita", "0,20", "O'tkazishlar tarixi, zakalat"]]
    s += [p("7. Risk signallari (risk profillari)", H1),
          p("Har bir signalning og'irligi <b>ma'lumotdan</b> olingan: signal bayonnomasi bor \"shubhali\" savdolarda (2–3 ishtirokchi, narx 1% dan kam tushgan) "
            "tasodifiy savdolarga nisbatan necha marta ko'p uchrashi o'lchangan (lift). Narx orqali aniqlangan signallar og'irligi 2 ga bo'lingan, "
            "chunki shubhali guruh narx bo'yicha tanlangan. Tanlash qoidasining o'zi bo'lgan signallarga 0,5 lik qat'iy \"ekspert\" og'irligi berilgan."),
          table(sig, [W * 0.38, W * 0.15, W * 0.12, W * 0.35]),
          p("<b>Ma'lumot \"signal emas\" degan belgilar:</b> takliflar 10 daqiqadan kam farq bilan yuborilgani, QQS xatosi, yagona ishtirokchi; "
            "reyestrdan: bir vaqtda ochilgan firmalar, hujjatda brend, bitta manzil (atigi 4 lot), buyurtmachi va g'olib bir manzilda "
            "(380 buyurtmachi tekshirildi — 0 holat). Ular oddiy savdolarda ham bir xil yoki ko'proq uchraydi yoki juda kam, shuning uchun og'irlik olmagan. "
            "Biz faqat ma'lumot tasdiqlagan signallarga ishonamiz. Xulosa: manzil asosidagi affillanganlik ochiq ma'lumotda deyarli ko'rinmaydi — "
            "asosiy dalil (ta'sischi, qarindoshlik) yopiq ma'lumotda va VM-653 bo'yicha uni portal o'zi tekshiradi.", SM),
          p("№ — Vazirlar Mahkamasining 01.12.2026 dagi 653-son qarori, 2-ilovadagi xavf indikatori raqami; 17-d — 2-nizomning 17-bandi \"d\" kichik bandi.", SM),
          p("<b>Ball:</b> ball = 100 × (1 − e<super>−S/2</super>), bu yerda S = yonga signallar og'irliklarining yig'indisi. Ball ≥ 70 bo'lsa — qizil "
            "(masalan, bitta juda kuchli yoki bir nechta o'rta signal).", B),
          PageBreak()]

    # ---------------------------------------------------------------- 7
    s += [p("8. AI qismi: qaysi model va nega", H1),
          table([["Qatlam", "Model", "Vazifasi", "Nega aynan shu"],
                 ["1. Asosiy ball", "Model v2: 23 ta signal, ma'lumotdan olingan og'irliklar", "Qizil/yashil, sabablar, tekshiruv qadamlari",
                  "O'zbekistonda label yo'q; har bir qaror tushuntirilishi shart; benchmark yangi bozorda oddiy screen ML'dan ishonchliroq ekanini ko'rsatdi"],
                 ["2. AI tekshiruv navbati", "PU learning + CatBoost + SHAP", "\"Kimni birinchi tekshirish kerak\" — inson ko'rmaydigan narx/vaqt/ball kombinatsiyalari",
                  "Jadvalli ma'lumotda eng kuchli usul; PU learning aynan \"bir qism musbat, qolgani noma'lum\" holatga mos"],
                 ["3. Tarmoq", "Louvain, PageRank, vositachilik", "Doim birga yuradigan firmalar guruhini topish",
                  "Kartel — bitta firma emas, guruh"]],
                [W * 0.15, W * 0.25, W * 0.28, W * 0.32]),
          p("Benchmark: real kartel ma'lumotida o'qitish va test", H2),
          p("O'zbekiston ma'lumotida label (y) yo'qligi uchun 5 ta model (LogReg, Random Forest, LightGBM, XGBoost, CatBoost) sud tasdiqlagan "
            "chet el kartellarida o'qitildi va tekshirildi (StratifiedGroupKFold — bitta kartel guruhi train va testga bo'linmaydi)."),
          table([["Natija", "Raqam", "Ma'nosi"],
                 ["Bir davlat ichida eng yaxshi (CatBoost/LightGBM)", "PR-AUC 0,74 (tasodifiy 0,41)", "Eng shubhali 10% ning ~80% i haqiqiy kartel"],
                 ["Boshqa davlatda test: oddiy narx tarqalishi qoidasi", "PR-AUC 0,59 (tasodifiy 0,25)", "Eng yaxshi ML'dan (0,55) yuqori"],
                 ["Chet el modelini O'zbekistonga qo'llash", "Tasodifiy lotlarning 73% iga \"yuqori\"", "Ishlamadi: bizda 2 ta taklif, u yerda 3+"]],
                [W * 0.40, W * 0.27, W * 0.33]),
          p("<b>Xulosa:</b> chet el ma'lumoti \"narx naqshi haqiqiy kartellarni topadi\" degan <b>dalil</b> bo'ldi, lekin modelni to'g'ridan-to'g'ri ko'chirib "
            "bo'lmaydi. Shuning uchun asosiy ball O'zbekistonning o'z signallaridan quriladi.", BOX),
          p("PU learning: kimni birinchi tekshirish kerak", H2),
          p("Musbat namunalar (P = 206 ta lot) — firmalari yoki komissiyasi <b>oldingi</b> savdolarda kelishuv belgilarini ko'rsatgan lotlar. "
            "Model ularni faqat <b>joriy lotdagi xatti-harakatdan</b> (narxlar, vaqt, ballar, malaka) ajratishni o'rganadi, shuning uchun tarixi yo'q yangi firmalarda ham ishlaydi. "
            "Natija: CatBoost PR-AUC 0,34 (tasodifiy 0,20) — zaif, lekin tasodifiydan yaxshi. Eng muhim naqshlar: texnik ballar farqi g'olibni hal qilgani, "
            "takliflar orasidagi vaqt, yutqazgan narxning boshlang'ich narxga yaqinligi."),
          p("<b>Muhim ta'rif:</b> PU learning <b>\"kimni birinchi tekshirish kerak?\"</b> degan savolga javob beradi, <b>\"kim aybdor?\"</b> degan savolga emas. "
            "U faqat tartib (\"eng yuqori X%\") sifatida ko'rsatiladi, ehtimol sifatida emas, va qizil/yashilni o'zi belgilamaydi.", BOX),
          PageBreak()]

    # ---------------------------------------------------------------- 8
    s += [p("9. Dashboard va rollar", H1),
          table([["Sahifa", "Nima ko'rsatadi"],
                 ["Umumiy ko'rinish", "Asosiy raqamlar, qizil/yashil ulushi, hududlar xaritasi, tarmoq ko'rinishi"],
                 ["Nazorat navbati", "Shartnoma kutayotgan lotlar: \"Komissiyadan\" murojaatlar eng tepada, keyin qizil, keyin \"AI: birinchi tekshirish uchun\"; xodimlar sig'imi; qaror paneli; jurnal"],
                 ["Rad etish guruhlari", "Lotni bir-biriga o'tkazgan firmalar halqasi: 127 guruh, 431 lot; yopiq halqalar va ikki tomonlama juftliklar"],
                 ["Savdo kartochkasi", "Ball, sabablar + VM-653 indikatori, \"Tekshirish:\" qadamlari, narx o'qi (boshlang'ich narxga nisbatan), takliflar vaqt chizig'i, juftlik tarixi, AI tekshiruv navbati, PDF"],
                 ["Komissiya kabineti", "Lot bosqichlari (e'lon → … → risk tekshiruvi → bayonnoma → shartnoma); faqat ishtirokchilar o'rtasidagi signallar"],
                 ["Tarmoq tahlili, kompaniya profili", "Firmalar grafi, klasterlar, PageRank, ego-tarmoq, radar, INN tarixi"],
                 ["Hududlar xaritasi", "14 viloyat bo'yicha qizil ulushi, tumanlar"],
                 ["Ma'lumot tahlili", "EDA grafiklari, profillar, benchmark jadvallari"],
                 ["Loyiha haqida", "Muammo, manbalar, qoidalar, jamoa (uz/ru/en)"]],
                [W * 0.28, W * 0.72]),
          p("Rollar: <b>Inspektor</b> → nazorat navbati; <b>Komissiya a'zosi</b> → faqat komissiya kabineti (umumiy ball va buyurtmachiga oid signallar ko'rinmaydi); "
            "<b>Rahbar</b> → umumiy ko'rinish. Dizayn my.gov.uz uslubida, light/dark rejim, o'zbek/rus/ingliz tillari. "
            "Ishga tushirish: <b>docker compose up --build</b> → http://localhost:8080 (internetsiz ham ishlaydi)."),
          p("10. Huquqiy va maxfiylik qoidalari", H1),
          *bullets(["Tizim ayblamaydi: \"qonunbuzarlik aniqlandi\" emas, \"tekshiruvga tavsiya etiladi\". Har bir xulosa oxirida ogohlantirish bor.",
                    "Tizim g'olibni tayinlamaydi va muqobil g'olibni nomlamaydi; qonuniy yo'llarni ko'rsatadi (tushuntirish so'rash, qo'mitaga murojaat).",
                    "Buyurtmachi bilan bog'liq signallar komissiyaga ko'rsatilmaydi (manfaatdor tomon o'zi haqidagi signalni ko'rmasligi kerak).",
                    "Yakka tadbirkorlar nomlari niqoblanadi; komissiya a'zolarining ismlari hech qayerda ko'rsatilmaydi.",
                    "Shoshilinch xaridlar: signal beriladi, lekin to'xtatish tavsiya etilmaydi.",
                    "Har bir raqamning manbasi docs/sources.md da."]),
          p("11. Halol cheklovlar", H1),
          *bullets(["O'zbekiston uchun real label yo'q — shuning uchun aniqlikni (precision/recall) hozir o'lchab bo'lmaydi. Jahon banki talabidagi 90/85 "
                    "pilotda qo'mitaning tasdiqlangan ishlari bilan o'lchanadi.",
                    "Bayonnoma tarixiga tayangan signallar tarix zich bo'lgan joyda kuchli ishlaydi; real tizimda har bir lotning bayonnomasi integratsiya orqali keladi.",
                    "PU modeli zaif (PR-AUC 0,34) va kalibrlanmagan — faqat tartib uchun.",
                    "Yopiq ma'lumotlar (JSHSHR, IP, qarindoshlik) hozircha yo'q; affillanganlikning asosiy dalili shu yerda.",
                    "Login yo'q (rollar faqat interfeysda); hududga bog'lanish lotlarning 77,7% ida."]),
          PageBreak()]

    # ---------------------------------------------------------------- 11
    s += [p("12. Joriy etish rejasi (qisqa)", H1),
          table([["Bosqich", "Nima qilinadi", "Natija"],
                 ["Pilot (3 oy)", "Bitta hudud/platforma; qo'mitaning 2025-yilgi tasdiqlangan ishlari label bo'ladi; navbatga tasodifiy 5% tekshiruv",
                  "Real precision/recall; chegara precision ≥ 0,90 bo'yicha"],
                 ["Integratsiya", "UZEX va xarid.icppa.uz bilan API; takliflar baholash bosqichida (shartnomagacha) keladi; IP/ERI, ta'sischilar (JSHSHR), "
                  "FHDY, e-faktura — qonuniy asos bilan", "Affillanganlikning to'g'ridan-to'g'ri dalili"],
                 ["Kengaytirish", "Barcha hududlar, rus tili, xodimlarga alert, oylik qayta kalibrlash", "Tizim har kuni o'rganadi"]],
                [W * 0.17, W * 0.53, W * 0.30]),
          p("Kelajakdagi AI: qo'mita labellari kelganda CatBoost to'liq o'qitiladigan modelga aylanadi (sinf og'irliklari, kalibrlash, chegara xodimlar "
            "sig'imiga moslanadi); graf neyron tarmoqlari va matn tahlili (texnik topshiriq bitta firmaga moslanganmi) — integratsiyadan keyin."),
          p("13. Hakam savollariga qisqa javoblar", H1),
          table([["Savol", "Javob"],
                 ["Label yo'q bo'lsa, AI qayerda?", "Signal og'irliklari ma'lumotdan olinadi; PU learning (CatBoost) tekshiruv navbatini beradi; tarmoq algoritmlari guruhlarni topadi; "
                  "benchmark real kartel ma'lumotida qilingan."],
                 ["Aniqlik qancha?", "Chet el real ma'lumotida PR-AUC 0,74 (bir davlat ichida). O'zbekiston uchun aniqlik pilotda o'lchanadi — buni ochiq aytamiz."],
                 ["Yolg'on signal ko'p bo'lsa?", "Tizim navbatni tartiblaydi, qarorni inson qiladi; qizil soni xodimlar sig'imiga mos (bugun 44 ta shartnomagacha qizil lot)."],
                 ["Shaxsiy ma'lumot?", "Faqat ochiq ma'lumot; YTT niqoblanadi; komissiya ismlari ko'rsatilmaydi; ma'lumot O'zbekistonda qoladi."],
                 ["Mavjud tizimlardan farqi?", "Shartnomagacha ishlaydi, har bir signal tushuntirilgan, ikki yo'nalishli yo'naltirish (komissiya / qo'mita), ochiq kod."]],
                [W * 0.30, W * 0.70]),
          Spacer(1, 6 * mm),
          p("Kod: github.com/diyorbek20037773/risk_for_consumer_projection · Batafsil: docs/ papkasi (data_plan, risk_profiles, model_plan, model_v2, "
            "pu_model, benchmark, rollout, architecture, sources).", SM)]

    out = ROOT / "docs" / "Risk_loyiha_tushuntirish.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Risk — loyiha ma'lumotnomasi", author="NeoTech")
    doc.build(s, onFirstPage=footer, onLaterPages=footer)
    return out


if __name__ == "__main__":
    print(build())
