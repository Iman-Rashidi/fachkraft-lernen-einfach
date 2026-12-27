#!/usr/bin/env python3
# Build offline PDF: PYTHONPATH=/tmp/pylibs python3 build_pdf.py
import json, os, html
import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, PageBreak, HRFlowable)

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "ihk-test-fachkraft-security.pdf")
CASES = json.load(open(os.path.join(BASE, "data-cases.json"), encoding="utf-8"))["cases"]
TERMS = json.load(open(os.path.join(BASE, "data-vocab.json"), encoding="utf-8"))["terms"]
SIM = json.load(open(os.path.join(BASE, "data-similar.json"), encoding="utf-8"))

pdfmetrics.registerFont(TTFont("FA", "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"))
pdfmetrics.registerFont(TTFont("FA-B", "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DE", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DE-B", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))

GOLD = HexColor("#C9A227"); INK = HexColor("#161616"); GREY = HexColor("#F4F1E8")

def esc(s): return html.escape(str(s or "")).replace("\n", "<br/>")
def fa_text(s): return get_display(arabic_reshaper.reshape(str(s)))

ST = {
 "de": ParagraphStyle("de", fontName="DE", fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=3),
 "de-b": ParagraphStyle("de-b", fontName="DE-B", fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=3),
 "fa": ParagraphStyle("fa", fontName="FA", fontSize=10, leading=16, textColor=HexColor("#333333"), alignment=TA_RIGHT, spaceAfter=4),
 "fa-b": ParagraphStyle("fa-b", fontName="FA-B", fontSize=10.5, leading=17, textColor=INK, alignment=TA_RIGHT, spaceAfter=4),
 "h1": ParagraphStyle("h1", fontName="DE-B", fontSize=20, leading=24, textColor=INK, spaceAfter=6),
 "h2": ParagraphStyle("h2", fontName="DE-B", fontSize=13.5, leading=17, textColor=HexColor("#6B5410"), spaceBefore=10, spaceAfter=4),
 "cover": ParagraphStyle("cover", fontName="DE-B", fontSize=29, leading=34, textColor=white, alignment=TA_CENTER),
 "cover2": ParagraphStyle("cover2", fontName="DE-B", fontSize=14, leading=18, textColor=HexColor("#F3E5B8"), alignment=TA_CENTER),
 "coverfa": ParagraphStyle("coverfa", fontName="FA-B", fontSize=16, leading=26, textColor=white, alignment=TA_CENTER),
}

def Pde(s, style="de"): return Paragraph(esc(s), ST[style])
def Pfa(s, style="fa", width=492):
    st = ST[style]; words = str(s).split(); lines = []; cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if cur and pdfmetrics.stringWidth(cand, st.fontName, st.fontSize) > width:
            lines.append(cur); cur = w
        else:
            cur = cand
    if cur: lines.append(cur)
    return Paragraph("<br/>".join(esc(fa_text(x)) for x in lines), st)

def footer(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setFont("DE", 8); canvas.setFillColor(HexColor("#666666"))
        canvas.drawString(15*mm, 12*mm, "IHK Test Fachkraft Security")
        canvas.drawRightString(195*mm, 12*mm, str(doc.page))
        canvas.setStrokeColor(GOLD); canvas.line(15*mm, 15*mm, 195*mm, 15*mm)
    canvas.restoreState()

def cover_bg(canvas, doc):
    canvas.saveState(); canvas.setFillColor(HexColor("#000000")); canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setStrokeColor(GOLD); canvas.setLineWidth(3); canvas.rect(12*mm, 12*mm, A4[0]-24*mm, A4[1]-24*mm, stroke=1, fill=0)
    canvas.restoreState()

doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=16*mm, bottomMargin=18*mm,
                      title="IHK Test Fachkraft Security", author="IHK Test Fachkraft Security")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
doc.addPageTemplates([PageTemplate(id="cover", frames=[frame], onPage=cover_bg),
                      PageTemplate(id="main", frames=[frame], onPage=footer)])

story = []
# Cover (first page uses cover template, then switch)
from reportlab.platypus import NextPageTemplate
story += [Spacer(1, 55*mm), Paragraph("IHK Test<br/>Fachkraft Security", ST["cover"]), Spacer(1, 8*mm),
          Paragraph("Schriftlich · Multiple Choice · Flashcards<br/>Schreibtest · Wörter", ST["cover2"]), Spacer(1, 10*mm),
          Pfa("یادگیری ساده و آسان — آلمانی با فارسی زیر آن", "coverfa"),
          Pfa("کتبی نمونه‌سؤال · چندگزینه‌ای · فلش‌کارت · تست نوشتاری مشابه · کلمات", "coverfa"),
          NextPageTemplate("main"), PageBreak()]

story += [Pde("So lernst du einfach", "h1"), Pfa("روش یادگیری خیلی ساده", "fa-b")]
for de, fa in [
 ("1. Persisch lesen und die Situation verstehen.", "۱. فارسی را بخوان و اتفاق را بفهم."),
 ("2. Deutsch lesen.", "۲. آلمانی را بخوان."),
 ("3. Selbst antworten, nicht kopieren.", "۳. خودت جواب بده؛ کپی نکن."),
 ("4. Prüfen und Musterantwort lesen.", "۴. بررسی کن و جواب نمونه را ببین."),
 ("5. Bei Fehlern einmal neu schreiben.", "۵. اگر اشتباه بود، یک بار دیگر بنویس."),
 ("Jeden Tag: 3 schriftliche Aufgaben + 5 Multiple Choice + 5 Flashcards.", "هر روز: ۳ سؤال کتبی + ۵ چندگزینه‌ای + ۵ فلش‌کارت."),
 ("Formel: Abstand und Eigenschutz → ruhig sprechen → Gefahr erklären → Hilfe holen → dokumentieren.", "فرمول: فاصله و حفاظت از خود ← آرام صحبت کن ← خطر را توضیح بده ← کمک بخواه ← ثبت کن."),
]:
    story += [Pde(de), Pfa(fa)]
story += [Pfa("سؤال‌های مشابه، تمرینی و ساخته‌شده به سبک امتحان‌اند؛ سؤال رسمی IHK نیستند. صفحه‌های ناقص نمونه‌ها ساخته نشده‌اند.")]

def task_block(t, title):
    out = [Pde(title, "h2"), Pde(t["sd"]), Pfa(t["sf"]), Pde(t["td"], "de-b"), Pfa(t["tf"], "fa-b"),
           Pde("Einfache Antwort: " + t["simple"]), Pde("Professionelle Antwort: " + t["pro"]),
           Pfa(t["mf"]), Pde("Achtung: " + t["trap"])]
    if t.get("terms"): out.append(Pde("Wörter: " + " · ".join(t["terms"])))
    out.append(HRFlowable(width="100%", color=GOLD, thickness=0.6, spaceAfter=4, spaceBefore=4))
    return out

story += [PageBreak(), Pde("Modul 1: Schriftlich – Musterfragen", "h1"), Pfa("ماژول ۱: کتبی نمونه‌سؤال‌ها — ۱۰ پرونده، ۵۱ سؤال، ۴۹۴ امتیاز تمرینی", "fa-b")]
for c in CASES:
    story += [Pde(c["title"], "h1"), Pfa(c["titleFa"], "fa-b"), Pde(c["exam"])]
    for t in c["tasks"]:
        story += task_block(t, f"Aufgabe {t['label']} · {t['points']} Punkte")

story += [PageBreak(), Pde("Modul 2: Multiple Choice", "h1"), Pfa("ماژول ۲: چندگزینه‌ای با جواب و توضیح", "fa-b")]
for i, q in enumerate(SIM["mcq"], 1):
    story += [Pde(f"{i}. {q['topic']}", "h2"), Pde(q["qd"], "de-b"), Pfa(q["qf"], "fa-b")]
    for j, o in enumerate(q["options"]):
        mark = "✓ " if j == q["answer"] else ""
        story += [Pde(f"{mark}{'ABCD'[j]}) {o['de']}"), Pfa(o["fa"])]
    story += [Pde("Erklärung: " + q["ed"]), Pfa(q["ef"])]

story += [PageBreak(), Pde("Modul 3: Flashcards – Wörter", "h1"), Pfa("ماژول ۳: فلش‌کارت کلمات — اول معنی را حدس بزن، بعد فارسی را بخوان", "fa-b")]
rows = [[Pde("Deutsch", "de-b"), Pfa("فارسی", "fa-b")]]
for t in TERMS:
    rows.append([Pde(t["term"] + "\n" + t["sentenceDe"]), Pfa(t["fa"] + " — " + t["sentenceFa"], width=230)])
table = Table(rows, colWidths=[doc.width*0.52, doc.width*0.48], repeatRows=1)
table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), GREY), ("GRID", (0,0), (-1,-1), 0.4, HexColor("#CCCCCC")),
                           ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
                           ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
story.append(table)

story += [PageBreak(), Pde("Modul 4: Schreibtest – ähnliche Fragen", "h1"), Pfa("ماژول ۴: تست نوشتاری سبک امتحان — سؤال‌های مشابه با جواب", "fa-b")]
for t in SIM["writing"]:
    story += task_block(t, f"{t['label']} · {t['points']} Punkte")

story += [PageBreak(), Pde("Modul 5: Wörter lernen", "h1"), Pfa("ماژول ۵: کلمات — روزی فقط ۵ کلمه با جمله آلمانی و فارسی در جدول فلش‌کارت", "fa-b"),
          Pde("Tipp: Wort laut lesen, Satz laut lesen, dann einen eigenen kurzen Satz schreiben."),
          Pfa("نکته: کلمه را بلند بخوان، جمله را بلند بخوان، بعد یک جمله کوتاه خودت بنویس.")]

doc.build(story)
print("PDF", OUT, os.path.getsize(OUT))
