"""Integration catalogue + SYNTHETIC live feed for the dashboard (user request, 2026-12-02).

  python scripts/make_integration_catalog.py

Writes:
  data/processed/integration_catalog.json   which agency systems Risk connects to, what fields arrive, how often,
                                            which indicators they unlock (VM-653 refs), and the CURRENT status:
                                            "real" (used today from open data), "sintetik" (simulated stream),
                                            "rejada" (planned, nothing shown yet)
  data/processed/integration_feed.parquet   SYNTHETIC event stream for the last 30 days (pseudonymised entities
                                            SF-xxxxxx / SL-xxxxxx; never real firms or real lots) — every row is_synthetic=True
  docs/integrations.md                      human-readable version (Uzbek)
Copies of the JSON/parquet go to data/demo so the API can serve them offline.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P, D = ROOT / "data" / "processed", ROOT / "data" / "demo"

CATALOG = [
    {"id": "uzex", "agency": "UZEX (etender.uzex.uz, xarid.uzex.uz) — savdo operatori", "status": "real+sintetik",
     "status_note": "Bitimlar va bayonnomalar (narxlar, ballar, vaqt) — REAL, ochiq. IP, ERI, qurilma — SINTETIK.",
     "fields": ["barcha takliflar (yutqazganlar ham) real vaqtda, bayonnomadan oldin", "taklif yuborilgan vaqt (soniyagacha)",
                "taklif yuborilgan IP manzil", "ERI sertifikati egasi (JSHSHR)", "qurilma/brauzer izi",
                "hujjat metama'lumoti (muallif, dastur, yaratilgan vaqt)", "zakalat/bank kafolati"],
     "frequency": "real vaqt (webhook) yoki har 15 daqiqada", "method": "REST API + webhook, VPN/hukumat tarmog'i",
     "indicators": ["same_ip", "same_esign", "fast_submissions", "cover_pair", "perennial_runner_up"],
     "vm653": ["2-ilova №22 (bir shaxs bergan takliflar)", "№9 (soxta taklif)", "№11"],
     "legal": "VM-653 4-band; operator bilan ma'lumot almashish bitimi"},
    {"id": "icppa", "agency": "Davlat xaridlari portali (xarid.icppa.uz) — Sanoat kooperatsiyasi va davlat xaridlari agentligi",
     "status": "real", "status_note": "Lotlar, ENKT kodi, viloyat/tuman — REAL, ochiq API (12 oy).",
     "fields": ["lot va reja-jadval", "ENKT tovar kodi", "viloyat, tuman", "texnik topshiriq matni", "malaka talablari", "shikoyatlar"],
     "frequency": "kuniga 1 marta (hozir), real vaqt (integratsiyada)", "method": "ochiq REST API",
     "indicators": ["brand_in_spec", "captive_customer (bozor ta'rifi)"], "vm653": ["2-ilova №1–3"],
     "legal": "ochiq ma'lumot (manba ko'rsatiladi)"},
    {"id": "registry", "agency": "Adliya vazirligi — yuridik shaxslar yagona davlat reyestri (my.gov.uz tadbirkorlar moduli)",
     "status": "real+sintetik", "status_note": "Manzil va ro'yxatdan o'tgan sana (orginfo.uz, 1 649 firma) — REAL. Ta'sischilar, ulushlar, rahbar — SINTETIK.",
     "fields": ["ta'sischilar (JSHSHR/STIR) va ulushlar", "rahbar (JSHSHR)", "ro'yxatdan o'tgan sana", "yuridik manzil", "o'zgarishlar tarixi"],
     "frequency": "kuniga 1 marta (o'zgarishlar)", "method": "SOAP/REST (Yagona interaktiv davlat xizmatlari portali orqali)",
     "indicators": ["same_founder", "registered_same_period", "same_address", "new_firm_winner"],
     "vm653": ["1-nizom (affillanganlik: ulush, rahbarlik)", "2-ilova №8, №21, №23"], "legal": "VM-653 1-nizom; 4-band"},
    {"id": "fhdy", "agency": "FHDY arxivi (Adliya vazirligi) — fuqarolik holati dalolatnomalari", "status": "sintetik",
     "status_note": "Qarindoshlik bog'lanishlari — SINTETIK.",
     "fields": ["yaqin qarindoshlar: ota-ona, aka-uka, opa-singil, farzandlar, er-xotin va ularning qarindoshlari (JSHSHR bo'yicha)"],
     "frequency": "so'rov bo'yicha (JSHSHR → qarindoshlar)", "method": "himoyalangan so'rov API, har bir so'rov jurnalga yoziladi",
     "indicators": ["relative_founders", "official_relative"],
     "vm653": ["1-nizom (yaqin qarindoshlik)", "manfaatlar to'qnashuvi"], "legal": "VM-653 1-nizom; shaxsga doir ma'lumotlar qonuni"},
    {"id": "labor", "agency": "Yagona milliy mehnat tizimi (Bandlik va kambag'allikni qisqartirish vazirligi)", "status": "sintetik",
     "status_note": "Kim qayerda ishlaydi — SINTETIK.",
     "fields": ["xodim (JSHSHR) → ish beruvchi (STIR)", "lavozim", "ishga kirgan/chiqqan sana"],
     "frequency": "kuniga 1 marta", "method": "REST API",
     "indicators": ["shared_staff (raqobatchilarda bir buxgalter/xodim)", "commission_conflict (komissiya a'zosi ishtirokchida ishlagan)"],
     "vm653": ["1-nizom", "2-ilova №22"], "legal": "VM-653 1-nizom"},
    {"id": "tax", "agency": "Soliq qo'mitasi — e-faktura (ESF), soliq to'lovchi reyestri, hisobotlar", "status": "sintetik",
     "status_note": "E-faktura bog'lanishlari, aylanma, xodimlar soni — SINTETIK.",
     "fields": ["e-faktura: sotuvchi ↔ xaridor, summa, sana", "QQS to'lovchi holati", "aylanma, xodimlar soni",
                "soliq hisobotlari yuborilgan IP", "kontakt telefoni", "soliq qarzi"],
     "frequency": "kuniga 1 marta (e-faktura — real vaqt)", "method": "REST API (my.soliq.uz backend)",
     "indicators": ["einvoice_link", "subcontract_to_loser (g'olib yutqazganga to'laydi)", "shell_firm (xodimsiz, aylanmasiz)", "same_phone"],
     "vm653": ["2-ilova №11", "№22", "17-d"], "legal": "VM-653 4-band; Soliq kodeksi (soliq siri — faqat vakolatli organ)"},
    {"id": "customs", "agency": "Bojxona qo'mitasi — yuk bojxona deklaratsiyalari (YuBD)", "status": "sintetik",
     "status_note": "Import deklaratsiyalari va brokerlar — SINTETIK.",
     "fields": ["importer (STIR)", "bojxona brokeri", "xorijiy yetkazib beruvchi", "TN VED kodi", "bojxona qiymati"],
     "frequency": "kuniga 1 marta", "method": "REST API",
     "indicators": ["customs_link (umumiy broker/xorijiy yetkazib beruvchi)", "overpricing (taklif narxi ≫ import qiymati)"],
     "vm653": ["2-ilova №7", "17-d"], "legal": "VM-653 4-band"},
    {"id": "depository", "agency": "Qimmatli qog'ozlar markaziy depozitariysi", "status": "sintetik",
     "status_note": "AJ aksiyadorlari — SINTETIK.", "fields": ["aksiyadorlik jamiyatlari aksiyadorlari va ulushlari"],
     "frequency": "haftada 1 marta", "method": "REST API", "indicators": ["same_founder (AJ)"],
     "vm653": ["1-nizom"], "legal": "VM-653 1-nizom"},
    {"id": "beneficiary", "agency": "Benefitsiar mulkdorlar ro'yxati", "status": "sintetik",
     "status_note": "Yakuniy egalari — SINTETIK.", "fields": ["yakuniy benefitsiar (JSHSHR)", "egalik zanjiri"],
     "frequency": "haftada 1 marta", "method": "REST API", "indicators": ["same_beneficiary"],
     "vm653": ["1-nizom"], "legal": "VM-653 1-nizom"},
    {"id": "mib", "agency": "Majburiy ijro byurosi, insofsiz ijrochilar reyestri", "status": "real",
     "status_note": "Bayonnomadagi malaka tekshiruvi natijalari orqali — REAL.", "fields": ["qarzdorlik", "insofsiz ijrochilar ro'yxati"],
     "frequency": "har savdoda", "method": "bayonnoma (hozir), API (integratsiyada)", "indicators": ["qualification context"],
     "vm653": ["—"], "legal": "ochiq/operator"},
    {"id": "banks", "agency": "Markaziy bank / tijorat banklari — bank kafolatlari va to'lovlar", "status": "rejada",
     "status_note": "Hozir ko'rsatilmaydi; alohida qonuniy asos kerak.",
     "fields": ["bank kafolati: bank, filial, berilgan vaqt", "shartnomadan keyingi to'lovlar (g'olib → yutqazgan)"],
     "frequency": "—", "method": "—", "indicators": ["same_guarantee_branch_time", "side_payment"],
     "vm653": ["2-ilova №9"], "legal": "bank siri — sud/qonun bilan"},
    {"id": "committee", "agency": "Raqobat qo'mitasi ichki bazasi — ko'rilgan ishlar va qarorlar", "status": "rejada",
     "status_note": "Pilotda ulanadi: modelni o'qitish uchun REAL labellar (eng muhim manba).",
     "fields": ["ish raqami, lotlar, firmalar", "qaror (tasdiqlangan/rad)", "jarima", "sxema turi"],
     "frequency": "har qarorda", "method": "ichki API", "indicators": ["label (y) — aniqlikni o'lchash va qayta o'qitish"],
     "vm653": ["2-nizom 11-band"], "legal": "qo'mita ichki"},
]

# Example payloads (SYNTHETIC, pseudonymised) and a generic icon hint per source, for the dashboard tile drawer.
EXTRA = {
    "uzex": ("gavel", {"lot": "SL-104233", "bid_id": "B-77812", "bidder": "SF-3a91c2", "submitted_at": "2026-12-02T22:41:07+05:00",
                        "ip": "10.x.x.17 (maskalangan)", "esign_holder": "P-5c1e0a (JSHSHR maskalangan)", "price": 1250000000,
                        "doc_meta": {"author": "user01", "app": "MS Word", "created": "2026-12-02T21:58:00"}, "is_synthetic": True}),
    "icppa": ("cart", {"lot_id": 1882301, "enkt": "42.11.10", "region": "Jizzax", "district": "Forish", "spec_text": "…",
                        "requirements": ["litsenziya", "3 yillik tajriba"], "source": "xarid.icppa.uz (real, ochiq)"}),
    "registry": ("building", {"stir": "SF-3a91c2", "reg_date": "2024-03-11", "address": "… (maskalangan)",
                              "founders": [{"person": "P-91ab02", "share": 0.6}, {"person": "P-0c7d4e", "share": 0.4}],
                              "director": "P-91ab02", "is_synthetic": True}),
    "fhdy": ("family", {"person": "P-91ab02", "relatives": [{"person": "P-7781fe", "relation": "aka-uka"},
                                                            {"person": "P-02d9aa", "relation": "turmush o'rtog'i"}], "is_synthetic": True}),
    "labor": ("badge", {"person": "P-55e0c1", "employer": "SF-8b20d7", "position": "bosh hisobchi", "from": "2023-01-10",
                        "to": None, "is_synthetic": True}),
    "tax": ("receipt", {"invoice_id": "ESF-2026-0099812", "seller": "SF-3a91c2", "buyer": "SF-8b20d7", "amount": 84000000,
                        "date": "2026-11-28", "seller_staff": 0, "seller_turnover_12m": 91000000, "is_synthetic": True}),
    "customs": ("ship", {"declaration": "GTD-26-114502", "importer": "SF-8b20d7", "broker": "BR-017", "foreign_supplier": "FS-2210",
                         "hs_code": "8471.30", "customs_value": 21000000, "is_synthetic": True}),
    "depository": ("chart-pie", {"issuer": "SF-c1d2e3", "shareholders": [{"holder": "P-91ab02", "share": 0.12}], "is_synthetic": True}),
    "beneficiary": ("key", {"company": "SF-3a91c2", "ultimate_owner": "P-91ab02", "chain": ["SF-3a91c2", "SF-c1d2e3"], "is_synthetic": True}),
    "mib": ("scale", {"stir": "SF-3a91c2", "debt": 0, "unfair_supplier": False, "source": "bayonnoma malaka tekshiruvi (real)"}),
    "banks": ("bank", None),
    "committee": ("shield", None),
}
for _c in CATALOG:
    _icon, _ex = EXTRA[_c["id"]]
    _c["icon_hint"], _c["example_payload"] = _icon, _ex


# Is each integration really needed? (joint review with the research session, 2026-12-03; verified on
# protocol_qualification: 6 checks run in all 1,065 tenders, 0.8-3.2% fail each; the "no affiliation" declaration is
# required in 225 tenders (21%), 4 failures, all formal; VM-653: the portal itself checks DIRECT affiliation).
# Risk adds INDIRECT, historical and cross-lot links and does not duplicate the portal.
NEED = {
    "uzex": ("minimal", "IP, ERI, metama'lumot — yashirin bog'lanishning eng arzon dalili (2-ilova №21, 22, 24)"),
    "icppa": ("minimal", "allaqachon ochiq; bozor ta'rifi va texnik topshiriq"),
    "registry": ("minimal", "faqat manzil, sana va O'ZGARISHLAR TARIXI (ta'sischilar almashuvi) — to'g'ridan-to'g'ri ulushni portal tekshiradi"),
    "tax": ("minimal", "faqat e-faktura grafi va telefon (yutqazganga subpudrat, №20, 23); soliq qarzi har tenderda allaqachon tekshiriladi"),
    "committee": ("minimal", "real labellar — aniqlikni o'lchash va qayta o'qitish"),
    "fhdy": ("portal", "qarindoshlikni VM-653 bo'yicha portal o'zi tekshiradi; Risk uchun shart emas, maxfiylik narxi eng yuqori"),
    "labor": ("keyinroq", "foydali, lekin birinchi navbatda emas"),
    "customs": ("keyinroq", "import narxi bilan solishtirish — keyingi bosqich"),
    "banks": ("keyinroq", "bank siri — alohida qonuniy asos"),
    "depository": ("allaqachon", "to'g'ridan-to'g'ri egalik — portal tekshiradi"),
    "beneficiary": ("allaqachon", "to'g'ridan-to'g'ri egalik — portal tekshiradi"),
    "mib": ("allaqachon", "har tenderda malaka tekshiruvida (1 065 / 1 065)"),
    "portal_rejections": ("minimal", "affillanganlik uchun rad etilgan takliflar jurnali — bepul, sifatli label manbai"),
    "complaints": ("kerak", "shikoyatlar kanali — signal va label manbai"),
}
NEED_UZ = {"minimal": "Minimal to'plam (birinchi navbat)", "kerak": "Kerak", "keyinroq": "Keyinroq",
           "portal": "Portal tekshiradi — Risk uchun shart emas", "allaqachon": "Xaridda allaqachon tekshiriladi"}
CATALOG += [
    {"id": "portal_rejections", "agency": "Davlat xaridlari portali — affillanganlik uchun rad etilgan takliflar jurnali",
     "status": "rejada", "status_note": "Hozir ochiq emas; label manbai sifatida pilotda ulanadi.",
     "fields": ["rad etilgan taklif, lot, firma", "rad etish sababi (ulush / rahbarlik / qarindoshlik)", "sana"],
     "frequency": "real vaqt", "method": "portal API", "indicators": ["label (y)"], "vm653": ["1-nizom"],
     "legal": "VM-653 3-band (portal moslashtiriladi)", "icon_hint": "ban", "example_payload": None},
    {"id": "complaints", "agency": "Shikoyatlar kanali (qo'mita / portal)", "status": "rejada",
     "status_note": "Shikoyat matni va lot — signal va label manbai.", "fields": ["shikoyat, lot, sana, holat"],
     "frequency": "kuniga 1 marta", "method": "API", "indicators": ["label (y)", "signal"], "vm653": ["2-nizom"],
     "legal": "qo'mita ichki", "icon_hint": "message", "example_payload": None},
]
for _c in CATALOG:
    _c["need"], _c["need_reason"] = NEED[_c["id"]]
    _c["need_label"] = NEED_UZ[_c["need"]]


# event templates per synthetic source: (event_type, indicator, detail template, daily mean)
EVENTS = {
    "uzex": [("same_ip", "same_ip", "2 ta taklif bir IP manzildan yuborildi", 3.0),
             ("same_esign", "same_esign", "2 ta taklif bir ERI egasi tomonidan imzolandi", 0.6),
             ("bid_received", "—", "Yangi taklif qabul qilindi (bayonnomadan oldin)", 140.0)],
    "registry": [("same_founder", "same_founder", "Ishtirokchilarda umumiy ta'sischi", 1.2),
                 ("founder_change", "—", "Ta'sischi o'zgardi", 25.0)],
    "fhdy": [("relative_founders", "relative_founders", "Ishtirokchilar ta'sischilari yaqin qarindosh", 1.5),
             ("official_relative", "official_relative", "Buyurtmachi mas'uli g'olib ta'sischisining qarindoshi", 0.2)],
    "labor": [("shared_staff", "shared_staff", "Raqobatchi firmalarda bir xodim (buxgalter) ishlaydi", 0.8)],
    "tax": [("einvoice_link", "einvoice_link", "Raqobatchilar o'rtasida e-faktura savdosi", 2.0),
            ("subcontract_to_loser", "subcontract_to_loser", "G'olib yutqazgan ishtirokchiga to'lov qildi (e-faktura)", 0.4),
            ("shell_firm", "shell_firm", "Ishtirokchida xodim yo'q, aylanma juda past", 0.7)],
    "customs": [("customs_link", "customs_link", "Raqobatchilarda umumiy bojxona brokeri", 0.6),
                ("overpricing", "overpricing", "Taklif narxi import qiymatidan 3 baravardan ko'p", 0.5)],
    "depository": [("same_shareholder", "same_founder", "AJ ishtirokchilarida umumiy aksiyador", 0.1)],
    "beneficiary": [("same_beneficiary", "same_beneficiary", "Ishtirokchilarning yakuniy egasi bitta", 0.3)],
}


def feed(days: int = 30, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    now = datetime(2026, 12, 2, 23, 59)
    rows = []
    for src, evs in EVENTS.items():
        for etype, ind, detail, lam in evs:
            for d in range(days):
                for _ in range(rng.poisson(lam)):
                    t = now - timedelta(days=d, seconds=int(rng.integers(0, 86400)))
                    a, b = rng.integers(0, 10**6, 2)
                    rows.append({"ts": t, "source": src, "event_type": etype, "indicator": ind, "detail": detail,
                                 "entity_a": f"SF-{a:06x}"[:9], "entity_b": f"SF-{b:06x}"[:9] if ind != "—" else None,
                                 "lot": f"SL-{int(rng.integers(0, 10**6)):06d}", "is_synthetic": True})
    return pd.DataFrame(rows).sort_values("ts", ascending=False).reset_index(drop=True)


def main() -> None:
    f = feed()
    summary = (f.assign(day=f.ts.dt.date.astype(str)).groupby(["source", "day"]).size().rename("events").reset_index())
    cat = {"generated_by": "python scripts/make_integration_catalog.py",
           "legend": {"real": "ochiq ma'lumotdan, bugun ishlatilmoqda", "sintetik": "SINTETIK oqim — integratsiya ssenariysi, real ma'lumot emas",
                      "real+sintetik": "bir qismi real (ochiq), bir qismi sintetik", "rejada": "rejalashtirilgan, ko'rsatilmaydi"},
           "sources": CATALOG,
           "minimal_set": [c["id"] for c in CATALOG if c["need"] == "minimal"],
           "pitch_line": "Biz portal allaqachon tekshirayotgan narsani takrorlamaymiz — faqat yashirin, tarixiy va lotlararo "
                         "bog'lanishlarni qo'shamiz; buning uchun 4 ta integratsiya yetarli (UZEX loglari, qo'mita ishlari va portal "
                         "rad etish jurnali, Adliya reyestri tarixi, soliq e-faktura grafi).",
           "qualification_fact": "6 ta talab (resurslar, huquqiy layoqat, soliq qarzi, MIB, bankrotlik, insofsizlar reyestri) "
                                 "1 065 / 1 065 tenderda tekshiriladi, har birida 0,8–3,2% ishtirokchi o'tmaydi; affillanganlik "
                                 "arizasi 225 tenderda (21%) talab qilingan, 4 ta rad — hammasi rasmiy (shakl yo'q).",
           "feed_summary_30d": {s: int(n) for s, n in f.groupby("source").size().items()},
           "feed_note": "integration_feed.parquet — barcha qatorlar is_synthetic=True; SF-/SL- taxalluslar, real firma/lot emas"}
    for d in (P, D):
        (d / "integration_catalog.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
        f.to_parquet(d / "integration_feed.parquet", index=False)
        summary.to_parquet(d / "integration_feed_daily.parquet", index=False)
    md = ["# Integratsiyalar katalogi (VM-653, 4-band)", "",
          "Holat: **real** — bugun ochiq ma'lumotdan ishlatilmoqda; **sintetik** — integratsiya ssenariysi uchun SINTETIK oqim "
          "(dashboardda \"SINTETIK\" belgisi bilan); **rejada** — ko'rsatilmaydi. Sintetik oqimda faqat taxalluslar (SF-/SL-).", ""]
    md += ["## Minimal to'plam (eng ko'p foyda, eng kam maxfiylik narxi)", "", cat["pitch_line"], "",
           "Ma'lumotdan fakt: " + cat["qualification_fact"], "",
           "| Manba | Zarurlik | Sabab |", "|---|---|---|"]
    md += [f"| {c['agency']} | {c['need_label']} | {c['need_reason']} |" for c in CATALOG]
    md += [""]
    for c in CATALOG:
        md += [f"## {c['agency']}", "", f"- **Holat:** {c['status']} — {c['status_note']}",
               f"- **Zarurlik:** {c['need_label']} — {c['need_reason']}",
               "- **Keladigan ma'lumot:** " + "; ".join(c["fields"]),
               f"- **Chastota / usul:** {c['frequency']} · {c['method']}",
               "- **Ochiladigan indikatorlar:** " + ", ".join(c["indicators"]),
               "- **VM-653:** " + ", ".join(c["vm653"]), f"- **Huquqiy asos:** {c['legal']}", ""]
    md += ["## Sintetik oqim (oxirgi 30 kun)", "", "| Manba | Hodisalar |", "|---|---|"]
    md += [f"| {s} | {n:,} |" for s, n in cat["feed_summary_30d"].items()]
    (ROOT / "docs" / "integrations.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(cat["feed_summary_30d"], ensure_ascii=False), len(f), "events")


if __name__ == "__main__":
    main()
