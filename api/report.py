"""Risk reports (PDF), docs/risk_framework.md section 3.

Two audiences:
- "committee": full report (score, level, lot-level reasons, rules). Reachable only from Committee views.
- "commission": built from the commission-filtered report — no risk score, level or lot-level (customer–supplier)
  reasons; only the supplier–supplier indicator, the bidder comparison and the recommendation.
"""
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

from . import i18n as I
from . import labels as L

FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
RED = colors.HexColor("#D64545")
GREEN = colors.HexColor("#2E9E5B")
ACCENT = colors.HexColor("#0068E0")
BORDER = colors.HexColor("#E5E7EB")
MUTED = colors.HexColor("#5A5A5A")
SURFACE = colors.HexColor("#F3F4F6")

_fonts_ok = False


def _fonts() -> tuple[str, str]:
    global _fonts_ok
    if not _fonts_ok:
        pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
        pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu", boldItalic="DejaVu-Bold")
        _fonts_ok = True
    return "DejaVu", "DejaVu-Bold"


def money(v) -> str:
    if v is None:
        return "—"
    return f"{v:,.0f}".replace(",", " ") + " " + {"uz": "so'm", "ru": "сум", "en": "UZS"}[I.cur()]


def num(v, nd=1) -> str:
    return "—" if v is None else I.dec(v, nd)


def pct(v) -> str:
    return "—" if v is None else I.pct(v)


def fdate(s) -> str:
    if not s:
        return "—"
    try:
        return datetime.fromisoformat(str(s)).strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return str(s)


def points_table(items: list[dict], st: dict, W: float) -> Table:
    """Reasons as a points table: indicator, "+N ball", reason, check step, VM-653 ref; observed-only rows greyed."""
    PT = I.POINTS[I.cur()]
    unit = {"uz": "ball", "ru": "балл", "en": "pts"}[I.cur()]
    grey = ParagraphStyle("g", parent=st["cell"], textColor=MUTED)
    data = [[Paragraph(h, st["cellb"]) for h in PT["cols"]]]
    styles = []
    for i, r in enumerate(items, start=1):
        obs = bool(r.get("observed_only"))
        cs = grey if obs else st["cell"]
        label = r.get("label") or r.get("key") or "—"
        pts = f"({PT['observed']})" if obs else f"+{int(r.get('points') or 0)} {unit}"
        text = r.get("text", "") + (f" — {PT['observed_note']}" if obs else "")
        data.append([Paragraph(escape(label), st["cellb"] if not obs else grey), Paragraph(escape(pts), cs),
                     Paragraph(escape(text), cs), Paragraph(escape(r.get("check") or "—"), cs),
                     Paragraph(escape(r.get("vm653") or "—"), cs)])
        if obs:
            styles.append(("BACKGROUND", (0, i), (-1, i), SURFACE))
    t = Table(data, colWidths=[W * x for x in (0.17, 0.09, 0.33, 0.27, 0.14)], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, BORDER), ("BACKGROUND", (0, 0), (-1, 0), SURFACE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")] + styles))
    return t


def build_pdf(lot: dict, audience: str = "committee") -> bytes:
    reg, bold = _fonts()
    T = I.t("pdf")
    commission = audience == "commission"
    st = {
        "title": ParagraphStyle("t", fontName=bold, fontSize=14, leading=18),
        "sub": ParagraphStyle("s", fontName=reg, fontSize=9, leading=12, textColor=MUTED),
        "h": ParagraphStyle("h", fontName=bold, fontSize=11, leading=14, spaceBefore=10, spaceAfter=4, textColor=ACCENT),
        "p": ParagraphStyle("p", fontName=reg, fontSize=9.5, leading=13, alignment=TA_LEFT),
        "cell": ParagraphStyle("c", fontName=reg, fontSize=8, leading=10),
        "cellb": ParagraphStyle("cb", fontName=bold, fontSize=8, leading=10),
        "small": ParagraphStyle("sm", fontName=reg, fontSize=8, leading=10.5, textColor=MUTED),
        "level": ParagraphStyle("lv", fontName=bold, fontSize=12, leading=16, textColor=colors.white),
    }

    def P(text, style="p"):
        return Paragraph(escape(str(text)), st[style])

    buf = io.BytesIO()
    title = T["title_commission"] if commission else T["title_committee"]
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                            bottomMargin=16 * mm, title=f"{L.PRODUCT} — {title} {lot['lot_number']}", author=L.PRODUCT)
    W = A4[0] - 30 * mm
    story = []
    head = Table([[Paragraph(f"{L.PRODUCT} — {escape(title)}", st["title"]),
                   Paragraph(f"{T['lot']} {escape(lot['lot_number'])}<br/>{T['made']}: {datetime.now():%d.%m.%Y %H:%M}",
                             ParagraphStyle("r", parent=st["sub"], alignment=2))]],
                 colWidths=[W * 0.64, W * 0.36])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                              ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story += [head, Spacer(1, 6)]

    rows = [
        (T["subject"], lot.get("title") or "—"),
        (T["customer"], f"{lot.get('customer_name') or '—'} ({lot.get('customer_stir') or '—'})"),
        (T["winner"], f"{lot.get('winner_name') or '—'} ({lot.get('winner_stir') or '—'})"),
        (T["date"], fdate(lot.get("protocol_date"))),
        (T["start"], money(lot.get("start_amount"))),
        (T["contract"], money(lot.get("contract_amount"))),
        (T["drop"], pct(lot.get("price_drop"))),
        (T["n"], str(lot.get("n_participants") or "—")),
    ]
    prot = lot.get("protocol") or {}
    if prot.get("available"):
        if prot.get("eval_method"):
            rows.append((T["eval"], f"{prot['eval_method']} ({T['min_score']}: {num(prot.get('min_score'), 0)})"))
        if prot.get("commission_size"):
            rows.append((T["commission_size"], str(prot["commission_size"])))
    t = Table([[Paragraph(k, st["cellb"]), Paragraph(escape(v), st["cell"])] for k, v in rows], colWidths=[W * 0.26, W * 0.74])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, BORDER), ("BACKGROUND", (0, 0), (0, -1), SURFACE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [t, Spacer(1, 8)]

    if commission:
        ind = lot.get("ss") or {}
        story.append(Paragraph(T["ss_indicator"], st["h"]))
        story.append(P(f"{ind.get('label', '—')} ({ind.get('count', 0)}/{ind.get('total', 0)})"))
        for f in ind.get("flags", []):
            story.append(P(f"• {f['label']}" + (f" [{f['vm653']}]" if f.get("vm653") else "")))
        if lot.get("reason_items"):
            story.append(Spacer(1, 4))
            story.append(points_table(lot["reason_items"], st, W))
    else:
        red = lot["risk_level"] == "qizil"
        lvl = T["level_red"](lot["risk_score"]) if red else T["level_green"](lot["risk_score"])
        lv = Table([[Paragraph(escape(lvl), st["level"])]], colWidths=[W])
        lv.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), RED if red else GREEN),
                                ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                                ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
        story.append(lv)
        if lot.get("verdict"):
            story.append(Spacer(1, 3))
            story.append(P(lot["verdict"]))

    story.append(Paragraph(T["compare"], st["h"]))
    if prot.get("available") and prot.get("bidders"):
        data = [[Paragraph(h, st["cellb"]) for h in T["cols"]]]
        styles = []
        for i, bd in enumerate(prot["bidders"], start=1):
            if bd["qualified"] is False:
                status = T["st_disq"] + (f": {bd['disqualify_reason'][:120]}" if bd.get("disqualify_reason") else "")
            elif bd["is_winner"]:
                status = T["st_win"]
            elif bd["is_reserve"]:
                status = T["st_res"]
            else:
                status = T["st_ok"]
            sig = " ".join(bd["hints"]) if bd["hints"] else (T["winner_lot_signal"] if (bd["has_signal"] and not commission) else "—")
            flag = "● " if bd["has_signal"] else ""
            diff = bd["price_diff"]
            data.append([
                Paragraph(str(int(bd["rank"])) if bd["rank"] is not None else "—", st["cell"]),
                Paragraph(escape(bd["name"]), st["cell"]),
                Paragraph(money(bd["price_total"]), st["cell"]),
                Paragraph((("+" if diff > 0 else "") + pct(diff)) if diff is not None else "—", st["cell"]),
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
        story.append(P(T["dot_note"], "small"))
    else:
        story.append(P(T["no_protocol"]))

    if not commission:
        story.append(Paragraph(T["why"], st["h"]))
        items = lot.get("reason_items") or [{"text": x} for x in (lot.get("reasons") or [])]
        if items:
            story.append(points_table(items, st, W))
            PT = I.POINTS[I.cur()]
            story.append(P(f"{PT['score_label']}: {lot.get('risk_score', 0)}. {PT['score_hint']}", "small"))
        else:
            story.append(P(T["none"]))
        if lot.get("top_anomaly_feature"):
            story.append(P(f"{T['anomaly']}: {lot['top_anomaly_feature']['label']}.", "small"))

    # Checklist: Committee = all routes + AI pattern checks; commission = route A (supplier–supplier) only
    checks = lot.get("checks") if commission else lot.get("checks_all")
    if checks:
        story.append(Paragraph(T["checks"], st["h"]))
        for c in checks:
            story.append(P(f"☐ {c}"))

    story.append(Paragraph(T["rec"], st["h"]))
    rec = lot.get("recommendation") or {}
    story.append(P("• " + rec.get("text", "")))
    for n in rec.get("notes", []):
        story.append(P("• " + n))

    story.append(Spacer(1, 12))
    disc = Table([[Paragraph(escape(I.t("disclaimer")) + "<br/>" + escape(I.t("sources"))
                             + f" · {T['lot_page']}: {escape(lot.get('lot_url', ''))}", st["small"])]], colWidths=[W])
    disc.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, BORDER), ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
                              ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.append(disc)

    def footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont(reg, 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(15 * mm, 9 * mm, f"{L.PRODUCT} · {I.t('sources')} · {T['footer']}")
        canvas.drawRightString(A4[0] - 15 * mm, 9 * mm, T["page"](_doc.page))
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
