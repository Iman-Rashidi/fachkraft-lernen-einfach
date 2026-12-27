#!/usr/bin/env python3
# Build offline PDF: PYTHONPATH=/tmp/pylibs python3 build_pdf.py
import json, os, html, re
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
FA = json.load(open(os.path.join(BASE, "data-fa.json"), encoding="utf-8"))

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

def split_de(text):
    return [x.strip() for x in re.split(r"(?<=[.!?])(?<!Abs\.)(?<!Nr\.)\s+(?=[A-ZÄÖÜ§0-9])", str(text or "").strip()) if x.strip()]

def pair_table(rows):
    """rows: list of (german, persian). German left, Persian right, sentence by sentence."""
    data = [[Pde(de), Pfa(fa, width=225)] for de, fa in rows]
    t = Table(data, colWidths=[doc.width*0.52, doc.width*0.48])
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,-1), HexColor("#FBF8EF")),
                           ("BOX", (0,0), (-1,-1), 0.5, GOLD),
                           ("INNERGRID", (0,0), (-1,-1), 0.3, HexColor("#E3D9BE")),
                           ("VALIGN", (0,0), (-1,-1), "TOP"),
                           ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
                           ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]))
    return t

def pairs(de_text, fa_list):
    ds = split_de(de_text); fas = list(fa_list or [])
    assert len(ds) == len(fas), (de_text, ds, fas)
    return pair_table(list(zip(ds, fas)))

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
          Pfa("آموزش به فارسی برای آماده‌شدن در امتحان — هر جمله آلمانی با ترجمه فارسی کنارش", "coverfa"),
          Pfa("کتبی نمونه‌سؤال · چندگزینه‌ای · فلش‌کارت · تست نوشتاری مشابه · کلمات", "coverfa"),
          NextPageTemplate("main"), PageBreak()]

story += [Pfa("روش آموزش: به فارسی یاد بگیر، برای امتحان آماده شو", "fa-b"),
          Pfa("آلمانی زبان مادری تو نیست؛ پس اول معنی را به فارسی می‌فهمی، بعد جمله آلمانی را یاد می‌گیری. کنار هر جمله آلمانی در این PDF ترجمه فارسی همان جمله هست. در امتحان جمله کوتاه و روشن امتیاز می‌گیرد؛ هر اقدام را در یک جمله جدا بنویس.")]
method_rows = [
 ("Zuerst die Situation auf Persisch verstehen.", "اول اتفاق را به فارسی بفهم."),
 ("Dann den deutschen Satz mit der persischen Übersetzung lesen.", "بعد جمله آلمانی را با ترجمه فارسی کنارش بخوان."),
 ("Auf die Punkte achten: 10 Punkte bedeuten etwa fünf Maßnahmen.", "به امتیاز نگاه کن: 10 امتیاز یعنی حدود پنج اقدام جدا."),
 ("Selbst antworten, nicht kopieren.", "خودت جواب بده؛ کپی نکن."),
 ("Prüfen und die Musterantwort Satz für Satz lesen.", "بررسی کن و جواب نمونه را جمله‌به‌جمله بخوان."),
 ("Bei Fehlern einmal neu schreiben.", "اگر اشتباه بود، یک بار دیگر بنویس."),
 ("Jeden Tag: 3 schriftliche Aufgaben + 5 Multiple Choice + 5 Flashcards.", "هر روز: 3 سؤال کتبی + 5 چندگزینه‌ای + 5 فلش‌کارت."),
 ("Ich halte Abstand und beachte den Eigenschutz.", "فاصله می‌گیرم و حفاظت از خود را رعایت می‌کنم."),
 ("Ich spreche ruhig und erkläre die Gefahr.", "آرام صحبت می‌کنم و خطر را توضیح می‌دهم."),
 ("Ich hole bei Bedarf Kollegen oder die Polizei.", "اگر لازم باشد، همکاران یا پلیس را صدا می‌زنم."),
 ("Ich dokumentiere den Vorfall.", "اتفاق را ثبت می‌کنم."),
]
story.append(pair_table(method_rows))
story += [Pfa("سؤال‌های مشابه، تمرینی و ساخته‌شده به سبک امتحان‌اند؛ سؤال رسمی IHK نیستند. صفحه‌های ناقص نمونه‌ها ساخته نشده‌اند.")]

def task_block(t, title, title_fa):
    out = [pair_table([(title, title_fa)]),
           Pfa("قدم 1: اتفاق را به فارسی بفهم، بعد جمله آلمانی را با ترجمه کنارش بخوان.", "fa-b"),
           pairs(t["sd"], t["sdFa"]),
           Pfa("قدم 2: دقیقاً چه کاری از تو خواسته‌اند؟", "fa-b"),
           pairs(t["td"], t["tdFa"]),
           Pfa("قدم 3: اول خودت به آلمانی بنویس. بعد جواب ساده را جمله‌به‌جمله با ترجمه فارسی بخوان:", "fa-b"),
           pairs(t["simple"], t["simpleFa"]),
           Pfa("جواب حرفه‌ای — همین نکته‌ها، کامل‌تر:", "fa-b"),
           pairs(t["pro"], t["proFa"]),
           Pfa("خلاصه نکته‌های مهم: " + t["mf"]),
           Pfa("دام امتحانی:", "fa-b"),
           pairs(t["trap"], t["trapFa"])]
    if t.get("terms"):
        out += [Pfa("کلمه‌های مهم این سؤال:", "fa-b"),
                pair_table([(x, FA["termFa"][x]) for x in t["terms"]])]
    out.append(HRFlowable(width="100%", color=GOLD, thickness=0.6, spaceAfter=4, spaceBefore=4))
    return out

story += [PageBreak(), pair_table([("Modul 1: Schriftlich – Musterfragen", "ماژول 1: کتبی نمونه‌سؤال‌ها — 10 پرونده، 51 سؤال، 494 امتیاز تمرینی")])]
for c in CASES:
    story += [pair_table([(c["title"], c["titleFa"]), (c["exam"], FA["examFa"][c["id"]])])]
    for t in c["tasks"]:
        story += task_block(t, f"Aufgabe {t['label']} · {t['points']} Punkte", f"سؤال {t['label']} · {t['points']} امتیاز")

story += [PageBreak(), pair_table([("Modul 2: Multiple Choice", "ماژول 2: چندگزینه‌ای با جواب و توضیح")])]
for i, q in enumerate(SIM["mcq"], 1):
    rows = [(f"{i}. {q['topic']}", f"{i}. {FA['topicFa'][q['topic']]}"), (q["qd"], q["qf"])]
    for j, o in enumerate(q["options"]):
        mark = "✓ " if j == q["answer"] else ""
        rows.append((f"{mark}{'ABCD'[j]}) {o['de']}", o["fa"]))
    rows.append(("Erklärung: " + q["ed"], "توضیح: " + q["ef"]))
    story += [pair_table(rows), Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Modul 3: Flashcards – Wörter", "ماژول 3: فلش‌کارت کلمات — ترجمه فارسی همیشه کنار جمله آلمانی است")])]
rows = [[Pde("Deutsch", "de-b"), Pfa("فارسی", "fa-b")]]
for t in TERMS:
    rows.append([Pde(t["term"] + "\n" + t["defDe"] + "\n" + t["sentenceDe"]), Pfa(t["fa"] + " — " + t["defFa"] + " — " + t["sentenceFa"], width=230)])
table = Table(rows, colWidths=[doc.width*0.52, doc.width*0.48], repeatRows=1)
table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), GREY), ("GRID", (0,0), (-1,-1), 0.4, HexColor("#CCCCCC")),
                           ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
                           ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
story.append(table)

story += [PageBreak(), pair_table([("Modul 4: Schreibtest – ähnliche Fragen", "ماژول 4: تست نوشتاری سبک امتحان — سؤال‌های مشابه با جواب")])]
for t in SIM["writing"]:
    story += task_block(t, f"{t['label']} · {t['points']} Punkte", f"مشابه {t['label'].split()[-1]} · {t['points']} امتیاز")

story += [PageBreak(), pair_table([("Modul 5: Wörter lernen", "ماژول 5: کلمات — روزی فقط 5 کلمه با جمله آلمانی و فارسی در جدول فلش‌کارت"),
          ("Tipp: Wort laut lesen, Satz laut lesen, dann einen eigenen kurzen Satz schreiben.",
           "نکته: کلمه را بلند بخوان، جمله را بلند بخوان، بعد یک جمله کوتاه خودت بنویس.")])]

doc.build(story)
print("PDF", OUT, os.path.getsize(OUT))
