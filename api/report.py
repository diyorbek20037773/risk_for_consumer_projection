"""Risk — commission risk report (PDF) — docs/risk_framework.md, section 3."""
from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import labels as L

FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
RED = colors.HexColor("#D64545")
GREEN = colors.HexColor("#2E9E5B")
ACCENT = colors.HexColor("#1F5FD1")
BORDER = colors.HexColor("#E3E6EB")
MUTED = colors.HexColor("#5B6472")
SURFACE = colors.HexColor("#F7F8FA")

_fonts_ok = False


def _fonts() -> tuple[str, str]:
    global _fonts_ok
    if not _fonts_ok:
        pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
        pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold",
                                      italic="DejaVu", boldItalic="DejaVu-Bold")
        _fonts_ok = True
    return "DejaVu", "DejaVu-Bold"


def money(v) -> str:
    if v is None:
        return "—"
    return f"{v:,.0f}".replace(",", " ") + " so'm"


def num(v, nd=1) -> str:
    if v is None:
        return "—"
    return f"{v:.{nd}f}".replace(".", ",")


def pct(v) -> str:
    if v is None:
        return "—"
    return f"{v:.1%}".replace(".", ",")


def fdate(s) -> str:
    if not s:
        return "—"
    try:
        return datetime.fromisoformat(str(s)).strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return str(s)


def build_pdf(lot: dict) -> bytes:
    reg, bold = _fonts()
    st = {
        "title": ParagraphStyle("t", fontName=bold, fontSize=15, leading=19, textColor=colors.black),
        "sub": ParagraphStyle("s", fontName=reg, fontSize=9, leading=12, textColor=MUTED),
        "h": ParagraphStyle("h", fontName=bold, fontSize=11, leading=14, spaceBefore=10, spaceAfter=4, textColor=ACCENT),
        "p": ParagraphStyle("p", fontName=reg, fontSize=9.5, leading=13, alignment=TA_LEFT),
        "cell": ParagraphStyle("c", fontName=reg, fontSize=8, leading=10),
        "cellb": ParagraphStyle("cb", fontName=bold, fontSize=8, leading=10),
        "small": ParagraphStyle("sm", fontName=reg, fontSize=8, leading=10.5, textColor=MUTED),
        "level": ParagraphStyle("lv", fontName=bold, fontSize=13, leading=17, textColor=colors.white),
    }
    P = lambda t, s="p": Paragraph(escape(str(t)) if s != "raw" else t, st[s if s != "raw" else "p"])  # noqa: E731

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=14 * mm, bottomMargin=16 * mm,
                            title=f"{L.PRODUCT} — risk xulosasi {lot['lot_number']}", author=L.PRODUCT)
    W = A4[0] - 30 * mm
    story = []

    head = Table([[Paragraph(f"{L.PRODUCT} — komissiya uchun risk xulosasi", st["title"]),
                   Paragraph(f"Lot № {escape(lot['lot_number'])}<br/>Tuzilgan: {datetime.now():%d.%m.%Y %H:%M}",
                             ParagraphStyle("r", parent=st["sub"], alignment=2))]],
                 colWidths=[W * 0.62, W * 0.38])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                              ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story += [head, Spacer(1, 6)]

    rows = [
        ("Savdo predmeti", lot.get("title") or "—"),
        ("Buyurtmachi", f"{lot.get('customer_name') or '—'} (STIR {lot.get('customer_stir') or '—'})"),
        ("G'olib", f"{lot.get('winner_name') or '—'} (STIR {lot.get('winner_stir') or '—'})"),
        ("Bayonnoma sanasi", fdate(lot.get("protocol_date"))),
        ("Boshlang'ich narx", money(lot.get("start_amount"))),
        ("Shartnoma narxi", money(lot.get("contract_amount"))),
        ("Narx pasayishi", pct(lot.get("price_drop"))),
        ("Ishtirokchilar soni", str(lot.get("n_participants") or "—")),
    ]
    prot = lot.get("protocol") or {}
    if prot.get("available"):
        if prot.get("eval_method"):
            rows.append(("Baholash usuli", f"{prot['eval_method']} (minimal ball: {num(prot.get('min_score'), 0)})"))
        if prot.get("commission_size"):
            rows.append(("Komissiya a'zolari soni", str(prot["commission_size"])))
    t = Table([[Paragraph(k, st["cellb"]), Paragraph(escape(v), st["cell"])] for k, v in rows],
              colWidths=[W * 0.26, W * 0.74])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, BORDER), ("BACKGROUND", (0, 0), (0, -1), SURFACE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [t, Spacer(1, 8)]

    red = lot["risk_level"] == "qizil"
    lvl_txt = (f"LOT XAVF DARAJASI: QIZIL ({lot['risk_score']}/100) — tekshiruvga tavsiya etiladi" if red
               else f"LOT XAVF DARAJASI: YASHIL ({lot['risk_score']}/100) — sezilarli xavf signali yo'q")
    lv = Table([[Paragraph(lvl_txt, st["level"])]], colWidths=[W])
    lv.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), RED if red else GREEN),
                            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    story += [lv]

    story.append(Paragraph("ISHTIROKCHILARNI SOLISHTIRISH", st["h"]))
    if prot.get("available") and prot.get("bidders"):
        hdr = ["O'rin", "Ishtirokchi", "Narx (QQS bilan)", "Narx farqi", "Tex. ball", "Yakuniy", "Holat", "Signallar"]
        data = [[Paragraph(h, st["cellb"]) for h in hdr]]
        styles = []
        for i, bd in enumerate(prot["bidders"], start=1):
            if bd["qualified"] is False:
                status = "Malakadan o'tmagan" + (f": {bd['disqualify_reason'][:120]}" if bd.get("disqualify_reason") else "")
            elif bd["is_winner"]:
                status = "G'olib"
            elif bd["is_reserve"]:
                status = "Zaxira g'olib"
            else:
                status = "Muvofiq"
            sig = " ".join(bd["hints"]) if bd["hints"] else ("Lot signallari g'olibga tegishli" if bd["has_signal"] else "—")
            flag = "● " if bd["has_signal"] else ""
            data.append([
                Paragraph(str(int(bd["rank"])) if bd["rank"] is not None else "—", st["cell"]),
                Paragraph(escape(bd["name"]), st["cell"]),
                Paragraph(money(bd["price_total"]), st["cell"]),
                Paragraph(("+" if (bd["price_diff"] or 0) > 0 else "") + pct(bd["price_diff"]) if bd["price_diff"] is not None else "—", st["cell"]),
                Paragraph(num(bd["tech_score"]), st["cell"]),
                Paragraph(num(bd["final_score"]), st["cell"]),
                Paragraph(escape(status), st["cell"]),
                Paragraph((f'<font color="#D64545">{flag}</font>' if flag else "") + escape(sig), st["cell"]),
            ])
            if bd["is_winner"]:
                styles.append(("BACKGROUND", (0, i), (-1, i), SURFACE))
        bt = Table(data, colWidths=[W * x for x in (0.075, 0.19, 0.13, 0.08, 0.07, 0.09, 0.115, 0.25)], repeatRows=1)
        bt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, BORDER), ("BACKGROUND", (0, 0), (-1, 0), SURFACE),
                                ("VALIGN", (0, 0), (-1, -1), "TOP")] + styles))
        story.append(bt)
        story.append(Paragraph("● — ishtirokchi bo'yicha bayonnomalar tarixidan xavf belgisi mavjud.", st["small"]))
    else:
        story.append(P(L.NO_PROTOCOL + ". Solishtirish jadvali bayonnoma yuklangandan keyin paydo bo'ladi."))

    story.append(Paragraph("NEGA SHUBHALI (asosiy sabablar)", st["h"]))
    reasons = lot.get("reasons") or []
    if reasons:
        for i, r in enumerate(reasons[:3], 1):
            story.append(P(f"{i}. {r}"))
    else:
        story.append(P("Sezilarli xavf signali yo'q."))
    active = [r for r in lot.get("rules", []) if r["active"]]
    if active:
        story.append(Spacer(1, 3))
        story.append(Paragraph("Yongan qoidalar: " + escape("; ".join(r["label"] for r in active)) + ".", st["small"]))
    if lot.get("top_anomaly_feature"):
        story.append(Paragraph(f"Anomaliya modeli bo'yicha asosiy omil: {escape(lot['top_anomaly_feature']['label'])}.",
                               st["small"]))

    story.append(Paragraph("TAVSIYA", st["h"]))
    rec = lot.get("recommendation") or {}
    story.append(P("• " + rec.get("text", "")))
    for n in rec.get("notes", []):
        story.append(P("• " + n))

    story.append(Spacer(1, 12))
    disc = Table([[Paragraph(escape(L.DISCLAIMER) + "<br/>" + escape(L.SOURCES)
                             + f" · Lot sahifasi: {escape(lot.get('lot_url', ''))}", st["small"])]], colWidths=[W])
    disc.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, BORDER), ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
                              ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.append(disc)

    def footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont(reg, 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(15 * mm, 9 * mm, f"{L.PRODUCT} · {L.SOURCES} · Xavf signali, ayblov emas")
        canvas.drawRightString(A4[0] - 15 * mm, 9 * mm, f"{_doc.page}-sahifa")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
