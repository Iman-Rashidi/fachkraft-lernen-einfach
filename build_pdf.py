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
CRIME = json.load(open(os.path.join(BASE, "data-crime.json"), encoding="utf-8"))
METHOD = json.load(open(os.path.join(BASE, "data-method.json"), encoding="utf-8"))
EXAM = json.load(open(os.path.join(BASE, "data-exam-modules.json"), encoding="utf-8"))
TOPICS = json.load(open(os.path.join(BASE, "data-topic-analysis.json"), encoding="utf-8"))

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

def pair_table(rows, numbered=False):
    """Each numbered block: German sentence, then immediately underneath in the
    same box its Persian translation. Clear gold separation between pairs."""
    data = []
    for idx, (de, fa) in enumerate(rows, 1):
        prefix = f"{idx}. " if numbered else ""
        data.append([Pde(prefix + "Deutsch: " + de if numbered else de)])
        data.append([Pfa(prefix + "ترجمه فارسی همان جمله بالا: " + fa if numbered else fa, width=470)])
    t = Table(data, colWidths=[doc.width])
    style = [("BOX", (0,0), (-1,-1), 1.2, GOLD),
             ("INNERGRID", (0,0), (-1,-1), 0.3, HexColor("#E3D9BE")),
             ("VALIGN", (0,0), (-1,-1), "TOP"),
             ("LEFTPADDING", (0,0), (-1,-1), 8), ("RIGHTPADDING", (0,0), (-1,-1), 8),
             ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6)]
    for i in range(0, len(data), 2):
        style.append(("BACKGROUND", (0,i), (-1,i), white))
        if i+1 < len(data):
            style.append(("BACKGROUND", (0,i+1), (-1,i+1), HexColor("#FBF3D9")))
            style.append(("LINEABOVE", (0,i+1), (-1,i+1), 0.8, GOLD))
        if i+2 < len(data):
            style.append(("LINEBELOW", (0,i+1), (-1,i+1), 2.2, GOLD))
    t.setStyle(TableStyle(style))
    return t

def pairs(de_text, fa_list):
    ds = split_de(de_text); fas = list(fa_list or [])
    assert len(ds) == len(fas), (de_text, ds, fas)
    return pair_table(list(zip(ds, fas)), numbered=True)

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
          Paragraph("1 Verhalten · 2 Recht · 3 Konzept · 4 WiSo · 5 Kundengespräch<br/>Antwortmethode · Straftat · Multiple Choice · Flashcards", ST["cover2"]), Spacer(1, 10*mm),
          Pfa("آموزش به فارسی برای آماده‌شدن در امتحان — هر جمله آلمانی با ترجمه فارسی کنارش", "coverfa"),
          Pfa("پنج ماژول جداگانه امتحان: رفتار · حقوق · کانسپت · WiSo · گفت‌وگوی مشتری", "coverfa"),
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
 ("Jeden Tag: 1 Schritt Antwortmethode + 3 schriftliche Aufgaben + 1 Lektion Straftat + 5 Multiple Choice + 5 Flashcards.", "هر روز: 1 قدم روش جواب + 3 سؤال کتبی + 1 درس جرم + 5 چندگزینه‌ای + 5 فلش‌کارت."),
 ("Tatbestand, Rechtswidrigkeit und Schuld prüfe ich der Reihe nach.", "عناصر جرم، غیرقانونی‌بودن و مسئولیت کیفری را به ترتیب بررسی می‌کنم."),
 ("Ein Verdacht ist noch keine Verurteilung.", "شک و ظن هنوز محکومیت نیست."),
 ("Ich teile die Punkte durch die geforderte Anzahl.", "امتیاز را بر تعداد خواسته‌شده تقسیم می‌کنم."),
 ("Jeder Satz enthält eine Maßnahme oder einen Grund.", "هر جمله یک اقدام یا یک دلیل دارد."),
 ("Ich halte Abstand und beachte den Eigenschutz.", "فاصله می‌گیرم و حفاظت از خود را رعایت می‌کنم."),
 ("Ich spreche ruhig und erkläre die Gefahr.", "آرام صحبت می‌کنم و خطر را توضیح می‌دهم."),
 ("Ich hole bei Bedarf Kollegen oder die Polizei.", "اگر لازم باشد، همکاران یا پلیس را صدا می‌زنم."),
 ("Ich dokumentiere den Vorfall.", "اتفاق را ثبت می‌کنم."),
]
story.append(pair_table(method_rows))
story += [Pfa("سؤال‌های مشابه، تمرینی و ساخته‌شده به سبک امتحان‌اند؛ سؤال رسمی IHK نیستند. صفحه‌های ناقص نمونه‌ها ساخته نشده‌اند.")]


# Numbered writing plan under every written question: code/formula + DE starter + FA underneath.
WRITING_PLANS = {
 "verhalten": ("GEFAHR → ABSTAND/EIGENSCHUTZ → RUHIG SPRECHEN → HILFE → DOKUMENTATION",
  "خطر ← فاصله و حفاظت از خود ← صحبت آرام ← کمک ← ثبت", [
  ("Gefahr und Tatsache nennen","خطر و واقعیت پرونده را نام ببر","Die Gefahr ist [Gefahr]. Betroffen ist [Person/Ort].","خطر [خطر] است. شخص یا مکان درگیر [شخص/مکان] است."),
  ("Abstand und Eigenschutz sichern","فاصله و حفاظت از خود را بنویس","Ich halte Abstand und beachte den Eigenschutz.","فاصله می‌گیرم و حفاظت از خود را رعایت می‌کنم."),
  ("Ruhig ansprechen und deeskalieren","صحبت آرام و کم‌کردن تنش را بنویس","Ich spreche ruhig, erkläre die Gefahr und deeskaliere.","آرام صحبت می‌کنم، خطر را توضیح می‌دهم و تنش را کم می‌کنم."),
  ("Hilfe holen und Maßnahme ausführen","کمک و اقدام عملی را بنویس","Ich hole Kollegen, den Einsatzleiter oder die Polizei und sichere den Bereich.","همکاران، رئیس عملیات یا پلیس را خبر می‌کنم و محل را امن می‌کنم."),
  ("Dokumentieren und übergeben","ثبت و تحویل را بنویس","Ich dokumentiere Zeit, Ort, Personen und Zeugen und übergebe den Vorfall.","زمان، مکان، اشخاص و شاهدان را ثبت می‌کنم و اتفاق را تحویل می‌دهم."),
  ("Ergebnis kontrollieren","نتیجه و بررسی پایانی را بنویس","Am Ende prüfe ich, ob die Gefahr beendet und die Person sicher ist.","در پایان بررسی می‌کنم خطر تمام شده و شخص امن است."),
  ("Nachbereiten","پیگیری بعد از اتفاق را بنویس","Ich melde den Vorfall weiter und bespreche Verbesserungen mit dem Team.","اتفاق را گزارش می‌کنم و بهبود کار را با تیم بررسی می‌کنم.")]),
 "recht": ("SACHVERHALT → RECHTSGRUNDLAGE → VORAUSSETZUNGEN → SUBSUMTION → ERGEBNIS",
  "واقعیت پرونده ← قانون ← شرط‌ها ← تطبیق با پرونده ← نتیجه", [
  ("Sachverhalt kurz nennen","واقعیت مهم پرونده را کوتاه بنویس","Im Fall geschieht Folgendes: [Tat/Verhalten].","در پرونده این اتفاق افتاده است: [عمل یا رفتار]."),
  ("Rechtsgrundlage nennen","قانون و ماده دقیق را بنویس","Rechtsgrundlage ist [§ ... StGB/StPO/BGB/GewO].","مبنای قانونی [ماده ...] است."),
  ("Voraussetzungen prüfen","شرط‌ها و عناصر قانون را بنویس","Voraussetzung ist, dass [Element 1] und [Element 2] vorliegen.","شرط این است که [عنصر 1] و [عنصر 2] وجود داشته باشند."),
  ("Auf den Fall anwenden","شرط‌ها را با واقعیت پرونده تطبیق بده","Hier liegt [Element] vor, weil [konkrete Tatsache].","اینجا [عنصر] وجود دارد، چون [واقعیت مشخص پرونده]."),
  ("Ergebnis und Maßnahme schreiben","نتیجه و اقدام مجاز را بنویس","Deshalb ist [Ergebnis] erfüllt; ich [erlaubte Maßnahme] und rufe bei Bedarf die Polizei.","پس [نتیجه] محقق است؛ [اقدام مجاز] را انجام می‌دهم و در صورت نیاز پلیس را خبر می‌کنم."),
  ("Grenze und Verhältnismäßigkeit nennen","حد و تناسب اقدام را بنویس","Die Maßnahme muss erforderlich und verhältnismäßig bleiben.","اقدام باید لازم و متناسب بماند."),
  ("Beweise und Dokumentation sichern","دلیل‌ها و ثبت را بنویس","Ich sichere Beweise und dokumentiere Zeit, Personen und Zeugen.","دلیل‌ها را حفظ می‌کنم و زمان، اشخاص و شاهدان را ثبت می‌کنم.")]),
 "crime": ("TAT → TATBESTAND → RECHTSWIDRIGKEIT → SCHULD → ERGEBNIS",
  "عمل ← عناصر جرم ← غیرقانونی‌بودن ← مسئولیت کیفری ← نتیجه", [
  ("Tat und Person nennen","عمل و شخص را بنویس","Die Person hat [Tat] begangen.","شخص [عمل] را انجام داده است."),
  ("Tatbestand prüfen","عناصر جرم را با ماده قانون بنویس","Der Tatbestand nach [§ ... StGB] ist erfüllt, weil [Elemente].","عناصر جرم طبق [ماده ...] محقق است، چون [عنصرها]."),
  ("Rechtswidrigkeit prüfen","دلیل موجه مثل دفاع مشروع را بررسی کن","Ein Rechtfertigungsgrund liegt nicht vor / liegt vor, weil [Grund].","دلیل موجه وجود ندارد / وجود دارد، چون [دلیل]."),
  ("Schuld prüfen","عمد، بی‌احتیاطی، سن و مسئولیت را بنویس","Die Person handelte vorsätzlich/fahrlässig und ist schuldfähig.","شخص عمداً یا از روی بی‌احتیاطی عمل کرده و مسئولیت کیفری دارد."),
  ("Ergebnis und sichere Maßnahme","نتیجه و اقدام امن را بنویس","Deshalb liegt [Straftat] vor; ich sichere die Lage, rufe die Polizei und dokumentiere.","پس [جرم] وجود دارد؛ محل را امن می‌کنم، پلیس را خبر می‌کنم و ثبت می‌کنم.")]),
 "konzept": ("INFORMATIONEN → RISIKOANALYSE → SCHUTZZIEL → MASSNAHMEN → KOSTEN → EMPFEHLUNG",
  "اطلاعات ← تحلیل ریسک ← هدف حفاظت ← اقدام‌ها ← هزینه ← توصیه", [
  ("Informationen sammeln","اطلاعات محل، شخص و خطر را بنویس","Zuerst sammle ich Informationen über Objekt, Personen, Zeiten und Schwachstellen.","اول اطلاعات محل، اشخاص، زمان‌ها و نقطه‌های ضعف را جمع می‌کنم."),
  ("Risikoanalyse schreiben","خطر، احتمال و پیامد را بنویس","Das Hauptrisiko ist [Gefahr]; die Folgen wären [Schaden].","خطر اصلی [خطر] است؛ پیامد آن [خسارت] خواهد بود."),
  ("Schutzziele festlegen","هدف حفاظت را روشن بنویس","Schutzziele sind der Schutz von Personen, Eigentum und Betrieb.","هدف‌ها حفاظت از اشخاص، اموال و ادامه کار است."),
  ("Technische Maßnahmen nennen","اقدام فنی بنویس","Technisch empfehle ich [Zutrittskontrolle/Video/Alarm/Beleuchtung].","از نظر فنی [کنترل ورود، دوربین، آلارم یا نور] را پیشنهاد می‌کنم."),
  ("Organisatorische und personelle Maßnahmen nennen","اقدام سازمانی و نیروی انسانی بنویس","Organisatorisch und personell empfehle ich [Regeln, Kontrollen, geschultes Personal].","از نظر سازمانی و نیروی انسانی [قانون، کنترل و نیروی آموزش‌دیده] را پیشنهاد می‌کنم."),
  ("Kosten berechnen","هزینه را با فرمول حساب کن","Die Kosten berechne ich aus Stunden mal Stundensatz plus Material, netto plus 19 Prozent Mehrwertsteuer, brutto.","هزینه را از ساعت ضرب‌در نرخ، به‌علاوه مواد، خالص به‌علاوه 19٪ مالیات و ناخالص حساب می‌کنم."),
  ("Empfehlung begründen","توصیه نهایی و دلیل را بنویس","Ich empfehle diese Lösung, weil sie wirksam, verhältnismäßig und bezahlbar ist.","این راه‌حل را پیشنهاد می‌کنم، چون مؤثر، متناسب و قابل پرداخت است.")]),
 "konzept-kosten": ("PERSONEN × STUNDEN × STUNDENSATZ + MATERIAL = NETTO; NETTO × 1,19 = BRUTTO",
  "نیرو × ساعت × نرخ + مواد = خالص؛ خالص × 1.19 = ناخالص", [
  ("Personen und Stunden einsetzen","تعداد نیرو و ساعت را بنویس","Ich rechne [Personen] mal [Stunden] gleich [Gesamtstunden].","حساب می‌کنم [نیرو] ضرب‌در [ساعت] برابر [ساعت کل]."),
  ("Personalkosten berechnen","هزینه نیرو را حساب کن","Die Personalkosten sind [Gesamtstunden] mal [Stundensatz] gleich [Betrag].","هزینه نیرو [ساعت کل] ضرب‌در [نرخ] برابر [مبلغ] است."),
  ("Material und Zuschläge addieren","مواد و اضافه‌های داده‌شده را اضافه کن","Dazu kommen Material und Zuschläge von [Betrag].","مواد و اضافه‌ها به مبلغ [مبلغ] اضافه می‌شود."),
  ("Nettobetrag nennen","مبلغ خالص را بنویس","Der Nettobetrag ist [Betrag] Euro.","مبلغ خالص [مبلغ] یورو است."),
  ("Mehrwertsteuer berechnen","مالیات 19٪ را حساب کن","Die Mehrwertsteuer beträgt 19 Prozent, also [Betrag] Euro.","مالیات 19٪ است، یعنی [مبلغ] یورو."),
  ("Bruttobetrag und Empfehlung schreiben","مبلغ ناخالص و توصیه را بنویس","Der Bruttobetrag ist [Betrag] Euro; ich empfehle das Angebot, weil [Grund].","مبلغ ناخالص [مبلغ] یورو است؛ پیشنهاد را توصیه می‌کنم، چون [دلیل].")]),
 "wiso": ("BEGRIFF → REGEL/GESETZ → BEISPIEL → ERGEBNIS",
  "تعریف ← قانون یا قاعده ← مثال ← نتیجه", [
  ("Begriff kurz erklären","اصطلاح را کوتاه تعریف کن","[Begriff] bedeutet [kurze Erklärung].","[اصطلاح] یعنی [توضیح کوتاه]."),
  ("Regel oder Gesetz nennen","قانون یا قاعده را بنویس","Die Regel ist: [Gesetz/Regel].","قاعده این است: [قانون یا قاعده]."),
  ("Beispiel aus der Aufgabe anwenden","مثال همان سؤال را بیاور","Im Beispiel bedeutet das [Anwendung].","در مثال یعنی [کاربرد]."),
  ("Ergebnis klar schreiben","نتیجه را روشن بنویس","Deshalb ist die Antwort: [Ergebnis].","پس جواب این است: [نتیجه]."),
  ("Ausnahme oder Grenze nennen","استثنا یا حد را اگر هست بنویس","Eine Ausnahme ist [Ausnahme].","یک استثنا [استثنا] است.")]),
 "kunde": ("BEGRÜSSUNG → BEDARF → KONZEPT → NUTZEN → EINWAND → ABSCHLUSS",
  "سلام و معرفی ← نیاز مشتری ← کانسپت ← فایده ← اعتراض ← پایان و توافق", [
  ("Begrüßen und vorstellen","سلام و معرفی کوتاه بنویس","Guten Tag, mein Name ist [Name]. Ich stelle Ihnen unser Sicherheitskonzept vor.","سلام، نام من [نام] است. کانسپت امنیتی ما را معرفی می‌کنم."),
  ("Bedarf und Risiko ansprechen","نیاز و خطر مشتری را بگو","Ihr wichtigstes Risiko ist [Gefahr]; Sie brauchen [Schutz].","خطر مهم شما [خطر] است؛ به [حفاظت] نیاز دارید."),
  ("Konzept einfach erklären","کانسپت را ساده توضیح بده","Unser Konzept besteht aus [technisch], [organisatorisch] und [personell].","کانسپت ما از [فنی]، [سازمانی] و [نیروی انسانی] تشکیل شده است."),
  ("Nutzen nennen","فایده برای مشتری را بگو","Der Nutzen für Sie ist mehr Sicherheit, weniger Schaden und klare Kontrolle.","فایده برای شما امنیت بیشتر، خسارت کمتر و کنترل روشن است."),
  ("Einwand ruhig beantworten","اعتراض را آرام جواب بده","Ich verstehe Ihre Sorge; deshalb ist die Lösung verhältnismäßig und bezahlbar.","نگرانی شما را می‌فهمم؛ برای همین راه‌حل متناسب و قابل پرداخت است."),
  ("Abschluss und nächsten Schritt vereinbaren","پایان و قدم بعدی را توافق کن","Als nächsten Schritt vereinbaren wir [Termin/Probe/Angebot].","به‌عنوان قدم بعدی [قرار، دوره آزمایشی یا پیشنهاد] را توافق می‌کنیم.")]),
 "englisch": ("SITUATION → GEFAHR → ANWEISUNG → HILFE → SICHERHEIT",
  "موقعیت ← خطر ← دستور روشن ← کمک ← امنیت", [
  ("Situation und Gefahr nennen","موقعیت و خطر را به انگلیسی یا آلمانی خواسته‌شده بنویس","Please stay calm. There is a danger here.","لطفاً آرام بمانید. اینجا خطر وجود دارد."),
  ("Klare Anweisung geben","دستور روشن و کوتاه بده","Please leave this area and follow me.","لطفاً این محل را ترک کنید و دنبال من بیایید."),
  ("Hilfe erklären","کمک را توضیح بده","I will call my colleague and the police.","همکارم و پلیس را خبر می‌کنم."),
  ("Sicherheit und Ergebnis nennen","امنیت و نتیجه را بگو","You are safe here. I will stay with you.","اینجا امن هستید. کنار شما می‌مانم."),
  ("Dokumentation ergänzen","ثبت اتفاق را اضافه کن","Afterwards I document time, place and witnesses.","بعد زمان، مکان و شاهدان را ثبت می‌کنم.")]),
}

def plan_kind(t, module):
    text = ((t.get("td") or "") + " " + (t.get("sd") or "") + " " + (t.get("simple") or "")).lower()
    if module == "crime":
        return "crime"
    if re.search(r"englisch|english|übersetz|translate", text):
        return "englisch"
    if module == "konzept" and re.search(r"kosten|angebot|rechnung|stundensatz|netto|brutto|mehrwertsteuer", text):
        return "konzept-kosten"
    if module in ("konzept", "wiso", "kunde"):
        return module
    if module == "recht" or re.search(r"§|stgb|stpo|bgb|gewo|bewachv|straftat|hausrecht|notwehr", text):
        return "recht"
    return "verhalten"

def writing_plan(t, module="writing"):
    code, code_fa, all_steps = WRITING_PLANS[plan_kind(t, module)]
    points = t.get("points") or 10
    n = 3 if points <= 4 else 4 if points <= 6 else 5 if points <= 10 else 6 if points <= 15 else len(all_steps)
    n = min(n, len(all_steps))
    steps = list(all_steps[:n])
    if n < len(all_steps) and plan_kind(t, module) != "wiso":
        steps[-1] = all_steps[-1]
    return code, code_fa, steps

def lined_writing_area(t):
    lines = 6 if (t.get("points") or 10) <= 6 else 8 if (t.get("points") or 10) <= 12 else 12
    rows = [[Pde(f"{i}. ")] for i in range(1, lines + 1)]
    table = Table(rows, colWidths=[doc.width])
    table.setStyle(TableStyle([
        ("BOX", (0,0), (-1,-1), 0.8, GOLD),
        ("LINEBELOW", (0,0), (-1,-2), 0.4, HexColor("#C9A22788")),
        ("BACKGROUND", (0,0), (-1,-1), HexColor("#FFFDF4")),
        ("LEFTPADDING", (0,0), (-1,-1), 7), ("RIGHTPADDING", (0,0), (-1,-1), 7),
        ("TOPPADDING", (0,0), (-1,-1), 7), ("BOTTOMPADDING", (0,0), (-1,-1), 7),
    ]))
    return [Pfa("برگه خط‌دار نوشتن — اول خودت با شماره‌های برنامه بنویس، بعد جواب نمونه را بخوان:", "fa-b"), table, Spacer(1, 3*mm)]

def writing_plan_block(t, module="writing"):
    code, code_fa, steps = writing_plan(t, module)
    points = t.get("points") or 10
    per = max(1, round(points / len(steps)))
    out = [Pfa("برنامه نوشتن همین سؤال — دقیقاً با این ترتیب شماره‌دار بنویس:", "fa-b"),
           pair_table([(code, code_fa)]),
           Pfa(f"این سؤال {points} امتیاز دارد؛ {len(steps)} قدم بنویس، هر قدم حدود {per} امتیاز. هر شماره یعنی یک یا دو جمله کوتاه آلمانی. اول برنامه را بخوان، بعد در برگه خط‌دار بنویس.")]
    for i, (title_de, title_fa, starter_de, starter_fa) in enumerate(steps, 1):
        keyword = ""
        if t.get("c") and i - 1 < len(t["c"]):
            keyword = " · کلمه کلیدی این قدم: " + str(t["c"][i-1]).split("|")[0]
        out.append(pair_table([(f"{i}. Deutsch: {title_de}. {starter_de}",
                                f"{i}. ترجمه فارسی همان کادر بالا: {title_fa}{keyword}. {starter_fa}")]))
        out.append(Spacer(1, 3*mm))
    out.append(Pfa("حالا خودت بنویس و شماره‌ها را در جواب هم بگذار: 1. ... 2. ... 3. ... تا ممتحن نکته‌ها را سریع ببیند.", "fa-b"))
    out += lined_writing_area(t)
    return out


def task_block(t, title, title_fa, module="writing"):
    out = [pair_table([(title, title_fa)]),
           Pfa("صورت سؤال: هر کادر شماره‌دار اول جمله آلمانی است و دقیقاً زیر همان جمله، داخل همان کادر، ترجمه فارسی‌اش است. ترجمه جدا نیست.", "fa-b"),
           pairs(t["sd"], t["sdFa"]),
           Pfa("دستور سؤال: هر کادر آلمانی بالا، فارسی همان جمله دقیقاً زیرش. کلمه دستوری و تعداد نکته را مشخص کن.", "fa-b"),
           pairs(t["td"], t["tdFa"])]
    out += writing_plan_block(t, module)
    out += [Pfa("جواب ساده: هر کادر شماره‌دار جمله آلمانی بالا و ترجمه فارسی همان جمله دقیقاً زیرش، داخل همان کادر:", "fa-b"),
           pairs(t["simple"], t["simpleFa"]),
           Pfa("جواب حرفه‌ای — همین نکته‌ها کامل‌تر؛ هر کادر آلمانی بالا، فارسی همان جمله زیرش:", "fa-b"),
           pairs(t["pro"], t["proFa"]),
           Pfa("خلاصه نکته‌های مهم: " + t["mf"]),
           Pfa("دام امتحانی:", "fa-b"),
           pairs(t["trap"], t["trapFa"])]
    if t.get("terms"):
        out += [Pfa("کلمه‌های مهم این سؤال:", "fa-b"),
                pair_table([(x[0], x[1]) if isinstance(x, list) else (x, FA["termFa"][x]) for x in t["terms"]])]
    out.append(HRFlowable(width="100%", color=GOLD, thickness=0.6, spaceAfter=4, spaceBefore=4))
    return out


# Prominent Persian chapter: key points to pass the written exam
story += [PageBreak(), pair_table([("Die wichtigsten Punkte zum Bestehen der schriftlichen Prüfung",
                                    "نکته‌های مهم قبولی در امتحان کتبی — این فصل را اول بخوان")]),
          Pfa("قانون طلایی قبولی: ممتحن نکته‌ها را می‌شمارد، نه جمله زیبا را. هر امتیاز یعنی یک نکته جدا. جمله کوتاه، روشن و مربوط به همان پرونده بنویس؛ هر اقدام یا هر دلیل در یک جمله جدا. جواب کلی و حفظی بدون اسم خطر، شخص و مکان پرونده امتیاز کم می‌گیرد.", "fa-b"),
          Pfa("استاندارد پاسخ‌نامه: اول امتیاز و کلمه دستوری و تعداد خواسته‌شده را ببین. بعد واقعیت‌های پرونده را مشخص کن: شخص، مکان، خطر، وسیله و زمان. بعد نکته‌ها را به تعداد امتیاز برنامه‌ریزی کن و شماره‌دار بنویس. در پایان بشمار و بررسی کن.", "fa-b")]
pass_rows = [
 ("Verhalten: 60 Minuten, 100 Punkte, zwei Fälle.", "رفتار: 60 دقیقه، 100 امتیاز، دو پرونده؛ برای هر پرونده حدود 30 دقیقه."),
 ("Recht: 90 Minuten, 100 Punkte, zwei Fälle.", "حقوق: 90 دقیقه، 100 امتیاز، دو پرونده؛ برای هر پرونده حدود 45 دقیقه."),
 ("Konzept: 90 Minuten, ein Konzept aus zwei Situationen wählen.", "کانسپت: 90 دقیقه؛ از دو موقعیت یکی را انتخاب کن و کانسپت کامل بنویس."),
 ("WiSo: 60 Minuten, kurze Fragen kurz beantworten.", "WiSo: 60 دقیقه؛ سؤال کوتاه را کوتاه و دقیق جواب بده، وقت را روی یک سؤال تلف نکن."),
 ("Kundengespräch: maximal 30 Minuten, Konzept vorstellen.", "گفت‌وگوی مشتری: حداکثر 30 دقیقه؛ کانسپت خودت را روشن معرفی کن."),
 ("10 Punkte bedeuten etwa fünf getrennte Maßnahmen.", "10 امتیاز یعنی حدود پنج اقدام جدا؛ هر اقدام حدود 2 امتیاز."),
 ("12 Punkte für vier Gründe bedeuten drei Punkte pro Grund.", "12 امتیاز برای چهار دلیل یعنی هر دلیل 3 امتیاز؛ دلیل را کامل بنویس."),
 ("Beschreiben heißt: Maßnahmen nennen und begründen.", "Beschreiben یعنی اقدام‌ها را نام ببر و دلیل بیاور؛ فقط فهرست کافی نیست."),
 ("Nennen heißt: nur aufzählen, kurz und vollständig.", "Nennen یعنی فقط نام ببر؛ کوتاه ولی کامل، بدون توضیح اضافه."),
 ("Prüfen heißt: Gesetz, Voraussetzungen, Anwendung, Ergebnis.", "Prüfen یعنی قانون، شرط‌ها، تطبیق با پرونده و نتیجه؛ هر چهار قدم لازم است."),
 ("Erläutern heißt: erklären, warum etwas so ist.", "Erläutern یعنی توضیح بده چرا؛ مثال پرونده را بیاور."),
 ("Formulieren heißt: den echten Satz schreiben, den man sagt.", "Formulieren یعنی جمله واقعی را بنویس که در موقعیت گفته می‌شود."),
 ("Ich halte Abstand und beachte den Eigenschutz.", "فاصله می‌گیرم و حفاظت از خود را رعایت می‌کنم؛ این جمله در رفتار تقریباً همیشه امتیاز دارد."),
 ("Ich spreche ruhig, erkläre die Gefahr und deeskaliere.", "آرام صحبت می‌کنم، خطر را توضیح می‌دهم و تنش را کم می‌کنم."),
 ("Ich hole Kollegen, den Einsatzleiter oder die Polizei.", "همکاران، رئیس عملیات یا پلیس را خبر می‌کنم؛ تنها قهرمان‌بازی نکن."),
 ("Bei Gefahr für Leben rufe ich sofort 112.", "در خطر جانی فوراً 112؛ برای جرم و خطر پلیس 110."),
 ("Ich dokumentiere den Vorfall mit Zeit und Zeugen.", "اتفاق را با ساعت و شاهد ثبت می‌کنم؛ ثبت‌نکردن امتیاز کم می‌کند."),
 ("Im Recht prüfe ich Tatbestand, Rechtswidrigkeit und Schuld.", "در حقوق عناصر جرم، غیرقانونی‌بودن و مسئولیت را به ترتیب بررسی می‌کنم."),
 ("Ein Verdacht ist noch keine Verurteilung.", "شک هنوز محکومیت نیست؛ مجازات را فقط دادگاه تعیین می‌کند."),
 ("Notwehr nach § 32 StGB braucht einen gegenwärtigen rechtswidrigen Angriff.", "دفاع مشروع طبق §32 نیاز به حمله فعلی و غیرقانونی دارد؛ دفاع باید لازم و متناسب باشد."),
 ("Die vorläufige Festnahme steht in § 127 StPO.", "بازداشت موقت در §127 StPO است، نه StGB؛ این اشتباه رایج را نکن."),
 ("Das Hausrecht erlaubt Verweis und Hausverbot, aber keine Gewalt ohne Grund.", "حق صاحب‌خانه اجازه اخراج و ممنوعیت ورود می‌دهد، ولی خشونت بدون دلیل نه."),
 ("Im Konzept: Informationen, Risikoanalyse, Schutzziele, Maßnahmen, Kosten, Empfehlung.", "در کانسپت ترتیب ثابت: اطلاعات، تحلیل ریسک، هدف حفاظت، اقدام‌ها، هزینه، توصیه."),
 ("Maßnahmen sind technisch, organisatorisch und personell.", "اقدام‌ها سه دسته‌اند: فنی، سازمانی و نیروی انسانی؛ هر سه را بنویس."),
 ("Kosten: Stunden mal Stundensatz, plus Material, netto, plus 19 Prozent, brutto.", "حساب کانسپت: ساعت × نرخ، به‌علاوه مواد، مبلغ خالص، به‌علاوه 19٪ مالیات، مبلغ ناخالص."),
 ("Am Ende zähle ich die Punkte und prüfe Anzahl, Gesetz und Sicherheit.", "در پایان نکته‌ها را می‌شمارم و تعداد، قانون و امنیت را بررسی می‌کنم."),
]
story.append(pair_table(pass_rows))
story += [Pfa("چه چیزهایی امتیاز کم می‌کند؟ جواب کلی بدون پرونده؛ تعداد کمتر از خواسته‌شده؛ فهرست خشک برای Erläutern؛ نتیجه حقوقی بدون شرط‌ها؛ خشونت و تهدید؛ فراموش‌کردن حفاظت از خود، کمک و ثبت؛ قانون اشتباه مثل §127 StGB؛ در کانسپت نبودن یکی از سه دسته اقدام یا نبودن حساب هزینه و توصیه.", "fa-b"),
          Pfa("اولویت مطالعه بر اساس تکرار سال‌ها: اول ارتباط و صحبت‌کردن، نظریه و مدل‌ها، تنش‌زدایی و انگلیسی در رفتار؛ در حقوق سرقت و مالکیت، دفاع مشروع، آسیب بدنی، اخاذی و حق صاحب‌خانه؛ در کانسپت ساختار ثابت و حساب هزینه؛ در WiSo قرارداد کار، دستمزد، بیمه اجتماعی و حفاظت کار. این اولویت از نمونه‌های واقعی است، پیش‌بینی قطعی نیست.", "fa-b"),
          Pfa("برنامه مطالعه ساده: هر روز یک ماژول جدا، سه سؤال از همان ماژول با نوشتن خودت، پنج فلش‌کارت. هفته‌ای یک بار یک پرونده کامل با زمان واقعی: رفتار 30 دقیقه، حقوق 45 دقیقه. سؤال اشتباه را همان هفته تکرار کن. شب امتحان فقط جمله‌های آماده و فصل نکته‌های قبولی را بخوان.", "fa-b"),
          Pfa("بررسی نهایی هر جواب: تعداد نکته‌ها درست است؟ کلمه دستوری رعایت شده؟ اسم خطر و شخص پرونده آمده؟ حفاظت از خود و کمک و ثبت هست؟ در حقوق قانون و شرط و نتیجه هست؟ جمله‌ها کوتاه‌اند؟ اگر همه بله است، جواب آماده است.", "fa-b")]

story += [PageBreak(), pair_table([("Antwortmethode für die schriftliche Prüfung", "روش جواب‌دادن در امتحان کتبی")]),
          Pfa(METHOD["introFa"]), Pfa(METHOD["sampleFa"]),
          pair_table([("Punkte", "امتیاز"), ("Operator", "کلمه دستوری"), ("Anzahl der Punkte", "تعداد نکته‌ها"),
                      ("Plan", "برنامه"), ("Kurze Sätze", "جمله‌های کوتاه"), ("Kontrolle", "بررسی نهایی")])]
for i, step in enumerate(METHOD["steps"], 1):
    story += [pair_table([(f"Schritt {i}: {step['titleDe']}", f"قدم {i}: {step['titleFa']}")]),
              Pfa("هدف: " + step["goalFa"], "fa-b"),
              pair_table([tuple(row) for row in step["pairs"]]), Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Operatoren in den Musterfragen", "کلمه‌های دستوری در نمونه‌سؤال‌ها")])]
for op in METHOD["operators"]:
    story += [pair_table([(op["wordDe"], op["wordFa"])]),
              Pfa("ممتحن چه می‌خواهد؟ " + op["wantFa"], "fa-b"),
              pair_table([tuple(row) for row in op["pairs"]]), Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Punkte, Stichpunkte und Zeit", "امتیاز، تعداد نکته و زمان")]),
          Pfa("این زمان‌ها برنامه تمرینی بر اساس نمونه‌ها هستند، نه قانون رسمی تصحیح. اگر تعداد مشخص در سؤال آمده، اول همان تعداد را بنویس.")]
for guide in METHOD["pointsGuide"]:
    story += [pair_table([(f"{guide['points']} Punkte", f"{guide['points']} امتیاز — {guide['notesFa']}"),
                          ("Verhalten: Zeit planen", "رفتار: " + guide["verhaltenFa"]),
                          ("Recht: Zeit planen", "حقوق: " + guide["rechtFa"]),
                          ("Tipp", "نکته: " + guide["tipFa"])]), Spacer(1, 3*mm)]

story += [pair_table([("Antwortstrukturen", "ساختارهای آماده جواب")])]
for structure in METHOD["structures"]:
    story += [pair_table([(structure["titleDe"], structure["titleFa"])]),
              Pfa("هدف: " + structure["goalFa"], "fa-b"),
              pair_table([tuple(row) for row in structure["pairs"]]), Spacer(1, 4*mm)]

sample_tasks = {t["id"]: (c, t) for c in CASES for t in c["tasks"]}
story += [PageBreak(), pair_table([("Gelöste Beispiele aus den Musterfragen", "مثال‌های حل‌شده از نمونه‌سؤال‌ها")]),
          Pfa("هر مثال را این‌طور بخوان: واقعیت‌ها، کلمه دستوری، تقسیم امتیاز، برنامه نکته‌ها، جواب ساده و حرفه‌ای و بررسی نهایی.")]
for i, example in enumerate(METHOD["examples"], 1):
    case_data, task = sample_tasks[example["taskId"]]
    story += [pair_table([(f"Beispiel {i}: {case_data['title']} · Aufgabe {task['label']} · {task['points']} Punkte",
                           f"مثال {i}: {case_data['titleFa']} · سؤال {task['label']} · {task['points']} امتیاز"),
                          (case_data["exam"], FA["examFa"][case_data["id"]])]),
              Pfa("چرا این مثال مهم است؟ " + example["whyFa"], "fa-b"),
              Pfa("واقعیت‌هایی که زیرخط می‌کشم:", "fa-b"),
              pair_table([tuple(row) for row in example["facts"]]),
              Pfa("کلمه دستوری: " + example["operatorFa"]),
              Pfa("تقسیم امتیاز: " + example["pointMathFa"]),
              Pfa("برنامه نکته‌ها پیش از نوشتن:", "fa-b")]
    for j, plan in enumerate(example["planFa"], 1):
        story.append(Pfa(f"{j}. {plan}"))
    story += task_block(task, f"Aufgabe {task['label']} · {task['points']} Punkte",
                        f"سؤال {task['label']} · {task['points']} امتیاز")
    story.append(Pfa("بررسی نهایی:", "fa-b"))
    for check in example["checkFa"]:
        story.append(Pfa("✔ " + check))
    story.append(Spacer(1, 5*mm))

story += [pair_table([("Fehler, die Punkte kosten", "دام‌هایی که امتیاز کم می‌کنند")]),
          pair_table([(trap["de"], trap["fa"]) for trap in METHOD["traps"]])]

if METHOD.get("readySentences"):
    story += [PageBreak(), pair_table([("Wichtige fertige Sätze für die Prüfung", "جمله‌های آماده و مهم امتحان — آلمانی، زیر هر جمله فارسی")]),
              Pfa("این جمله‌ها را حفظ کن و با اسم خطر و شخص پرونده عوض کن؛ عیناً برای همه سؤال‌ها کپی نکن.")]
    for i in range(0, len(METHOD["readySentences"]), 10):
        story += [pair_table([tuple(row) for row in METHOD["readySentences"][i:i+10]]), Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Wichtige und wiederkehrende Themen der Jahre", "موضوع‌های مهم و پرتکرار در سال‌ها")]),
          Pfa(TOPICS["basisFa"]),
          Pfa("دقیقاً 40 داستان و سؤال مشابه متفاوت در برنامه هست: 16 تست نوشتاری عمومی + 8 کانسپت + 8 WiSo + 8 گفت‌وگوی مشتری.")]
if TOPICS.get("catalogue"):
    cat = TOPICS["catalogue"]
    story += [pair_table([(cat["titleDe"], cat["titleFa"])]), Pfa(cat["sourceFa"])]
    if cat.get("validityFa"):
        story.append(Pfa(cat["validityFa"], "fa-b"))
    if cat.get("updates"):
        story += [Pfa("قانون و فناوری به‌روز — این‌ها را با نسخه امروز یاد بگیر:", "fa-b"),
                  pair_table([tuple(row) for row in cat["updates"]]), Spacer(1, 4*mm)]
    for module in cat["modules"]:
        story += [pair_table([(module["titleDe"], module["titleFa"]),
                              (module["formDe"], module["formFa"]),
                              (f"{module['minutes']} Minuten", f"{module['minutes']} دقیقه")]),
                  pair_table([tuple(row) for row in module["areas"]]), Spacer(1, 3*mm)]
for i, topic in enumerate(TOPICS["topics"], 1):
    story += [pair_table([(f"{i}. {topic['titleDe']}", f"{i}. {topic['titleFa']} · {topic['priorityFa']}"),
                          (f"{topic['tasks']} Aufgaben · {topic['points']} Übungspunkte", f"{topic['tasks']} سؤال · {topic['points']} امتیاز تمرینی"),
                          ("Jahre: " + " · ".join(topic["years"]), "سال‌ها: " + " · ".join(topic["years"])),
                          ("Module: " + " · ".join(topic["modules"]), "ماژول: " + " · ".join(topic["modules"]))]),
              Pfa("چطور تمرین کنم؟ " + topic["adviceFa"]), Spacer(1, 3*mm)]

# Five separate exam modules: Verhalten, Recht, Konzept, WiSo, Kundengespräch.
case_by_id = {c["id"]: c for c in CASES}
for module in EXAM["modules"]:
    module_tasks = []
    if module.get("caseIds"):
        for case_id in module["caseIds"]:
            module_tasks.extend(case_by_id[case_id]["tasks"])
    else:
        module_tasks = module["tasks"]
    module_points = sum(t["points"] for t in module_tasks)
    story += [PageBreak(), pair_table([
        (f"Prüfungsmodul {module['number']}: {module['titleDe']}", f"ماژول {module['number']} امتحان: {module['titleFa']}"),
        (module["formDe"], module["formFa"]),
        (f"{module['minutes']} Minuten · {module['weight']} Prozent", f"{module['partFa']} · {module['minutes']} دقیقه · {module['weight']}% نمره"),
    ]), Pfa("هدف این ماژول: " + module["goalFa"], "fa-b"), Pfa("منبع سؤال‌ها: " + module["sourceFa"]),
        Pfa(f"در این ماژول {len(module_tasks)} سؤال و {module_points} امتیاز تمرینی هست. فقط همین ماژول را بخوان و با ماژول دیگر قاطی نکن."),
        Pfa("ساختار جواب همین ماژول:", "fa-b"), pair_table([tuple(row) for row in module["structure"]])]
    if module.get("calc"):
        calc = module["calc"]
        story += [pair_table([(calc["titleDe"], calc["titleFa"])]), Pfa(calc["introFa"]),
                  pair_table([tuple(row) for row in calc["pairs"]]), Spacer(1, 4*mm)]
    if module.get("caseIds"):
        for case_id in module["caseIds"]:
            c = case_by_id[case_id]
            story += [pair_table([(c["title"], c["titleFa"]), (c["exam"], FA["examFa"][c["id"]])])]
            for t in c["tasks"]:
                story += task_block(t, f"Aufgabe {t['label']} · {t['points']} Punkte", f"سؤال {t['label']} · {t['points']} امتیاز", module["id"])
    else:
        for t in module["tasks"]:
            story += task_block(t, f"{t['label']} · {t['points']} Punkte", f"{module['shortFa']} · {t['label']} · {t['points']} امتیاز", module["id"])

story += [PageBreak(), pair_table([("Übung A: Multiple Choice", "تمرین کمکی A: چندگزینه‌ای با جواب و توضیح")])]
for i, q in enumerate(SIM["mcq"], 1):
    rows = [(f"{i}. {q['topic']}", f"{i}. {FA['topicFa'][q['topic']]}"), (q["qd"], q["qf"])]
    for j, o in enumerate(q["options"]):
        mark = "✓ " if j == q["answer"] else ""
        rows.append((f"{mark}{'ABCD'[j]}) {o['de']}", o["fa"]))
    rows.append(("Erklärung: " + q["ed"], "توضیح: " + q["ef"]))
    story += [pair_table(rows), Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Übung B: Flashcards – Wörter", "تمرین کمکی B: فلش‌کارت کلمات — ترجمه فارسی همیشه کنار جمله آلمانی است")])]
rows = [[Pde("Deutsch", "de-b"), Pfa("فارسی", "fa-b")]]
for t in TERMS:
    rows.append([Pde(t["term"] + "\n" + t["defDe"] + "\n" + t["sentenceDe"]), Pfa(t["fa"] + " — " + t["defFa"] + " — " + t["sentenceFa"], width=225)])
table = Table(rows, colWidths=[doc.width*0.52, doc.width*0.48], repeatRows=1)
table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), GREY), ("GRID", (0,0), (-1,-1), 0.4, HexColor("#CCCCCC")),
                           ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
                           ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]))
story.append(table)

story += [PageBreak(), pair_table([("Übung C: Schreibtest – ähnliche Fragen", "تمرین کمکی C: تست نوشتاری سبک امتحان — سؤال‌های مشابه با جواب")])]
for t in SIM["writing"]:
    story += task_block(t, f"{t['label']} · {t['points']} Punkte", f"مشابه {t['label'].split()[-1]} · {t['points']} امتیاز")

story += [PageBreak(), pair_table([("Übung D: Wörter lernen", "تمرین کمکی D: کلمات — روزی فقط 5 کلمه با جمله آلمانی و فارسی در جدول فلش‌کارت"),
          ("Tipp: Wort laut lesen, Satz laut lesen, dann einen eigenen kurzen Satz schreiben.",
           "نکته: کلمه را بلند بخوان، جمله را بلند بخوان، بعد یک جمله کوتاه خودت بنویس.")])]

story += [PageBreak(), pair_table([("Übung E: Straftat, Tatbestand und Verurteilung", "تمرین کمکی E: جرم، عناصر جرم و محکومیت")]),
          Pfa(CRIME["introFa"]),
          pair_table([("1. Tatbestand", "1. عناصر جرم"), ("2. Rechtswidrigkeit", "2. غیرقانونی‌بودن"),
                      ("3. Schuld", "3. مسئولیت کیفری"), ("4. Urteil des Gerichts", "4. حکم دادگاه")])]
for lesson in CRIME["lessons"]:
    story += [pair_table([(lesson["titleDe"], lesson["titleFa"])]),
              Pfa("هدف: " + lesson["goalFa"], "fa-b"),
              pair_table([tuple(row) for row in lesson["pairs"]]),
              Pfa("کلمه‌های کلیدی:", "fa-b"),
              pair_table([tuple(row) for row in lesson["terms"]]),
              Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Wichtige Straftaten und ihre Elemente", "جرم‌های مهم و عناصر آن‌ها")])]
for offense in CRIME["offenses"]:
    story += [pair_table([(offense["section"] + " " + offense["nameDe"], offense["nameFa"])]),
              Pfa("کلید یادگیری: " + offense["goalFa"], "fa-b"),
              pair_table([tuple(row) for row in offense["elements"]]),
              Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Multiple Choice: Straftat und Verurteilung", "چندگزینه‌ای جرم و محکومیت با جواب و توضیح")])]
for i, q in enumerate(CRIME["mcq"], 1):
    rows = [(f"{i}. {q['topicDe']}", f"{i}. {q['topicFa']}"), (q["qd"], q["qf"])]
    for j, o in enumerate(q["options"]):
        mark = "✓ " if j == q["answer"] else ""
        rows.append((f"{mark}{'ABCD'[j]}) {o['de']}", o["fa"]))
    rows.append(("Erklärung: " + q["ed"], "توضیح: " + q["ef"]))
    story += [pair_table(rows), Spacer(1, 4*mm)]

story += [PageBreak(), pair_table([("Schreibfälle: Straftat prüfen", "پرونده‌های نوشتاری: بررسی جرم با جواب ساده و حرفه‌ای")])]
for t in CRIME["cases"]:
    story += [pair_table([(t["titleDe"] + f" · {t['points']} Punkte", t["titleFa"] + f" · {t['points']} امتیاز")]),
              Pfa("صورت سؤال: هر کادر شماره‌دار اول جمله آلمانی است و دقیقاً زیر همان جمله، داخل همان کادر، ترجمه فارسی‌اش است. ترجمه جدا نیست.", "fa-b"),
              pair_table([(t["sd"], t["sf"])]),
              Pfa("دستور سؤال: هر کادر آلمانی بالا، فارسی همان جمله دقیقاً زیرش. کلمه دستوری و تعداد نکته را مشخص کن.", "fa-b"),
              pair_table([(t["td"], t["tf"])])]
    story += writing_plan_block(t, "crime")
    story += [Pfa("جواب ساده: هر کادر شماره‌دار جمله آلمانی بالا و ترجمه فارسی همان جمله دقیقاً زیرش، داخل همان کادر:", "fa-b"),
              pair_table([tuple(row) for row in t["simplePairs"]], numbered=True),
              Pfa("جواب حرفه‌ای — بررسی حقوقی کامل‌تر؛ هر کادر آلمانی بالا، فارسی همان جمله زیرش:", "fa-b"),
              pair_table([tuple(row) for row in t["proPairs"]], numbered=True),
              Pfa("خلاصه نکته‌های مهم: " + t["mf"]),
              Pfa("دام امتحانی:", "fa-b"),
              pair_table([tuple(row) for row in t["trapPairs"]], numbered=True),
              HRFlowable(width="100%", color=GOLD, thickness=0.6, spaceAfter=4, spaceBefore=4)]

doc.build(story)
print("PDF", OUT, os.path.getsize(OUT))
