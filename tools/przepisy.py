"""Wygeneruj pięć kart A4. Wymaga ReportLab i czcionki Noto Sans."""

import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

recipes = json.loads(Path("builtin/kuchnia/levels.json").read_text())
pdfmetrics.registerFont(
    TTFont("Body", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf")
)
pdfmetrics.registerFont(TTFont("Title", "assets/Nunito.ttf"))
w, h = A4
c = Canvas("Przepisy-Tosi.pdf", pagesize=A4, invariant=True)
c.setTitle("Kuchnia Tosi • 10 przepisów do wspólnego gotowania")
c.setAuthor("Wyspa Odkrywców")
ink = "#173952"
sea = "#156a6b"
gold = "#ffcb52"


def rounded(x, y, width, height, r, color):
    c.setFillColor(HexColor(color))
    c.roundRect(x, y, width, height, r, stroke=0, fill=1)


def label(x, y, text, sz=11, f="Body", color=ink, align="left"):
    c.setFillColor(HexColor(color))
    c.setFont(f, sz)
    {"left": c.drawString, "mid": c.drawCentredString, "right": c.drawRightString}[
        align
    ](x, y, text)


def dish(index, top):
    r = recipes[index]
    rounded(30, top - 312, w - 60, 312, 17, "#e8f6f1" if index % 2 == 0 else "#fdf1dd")
    rounded(33, top - 309, w - 66, 240, 15, "#ffffff")
    icon = f"assets/stamps/{ord(r['icon']):x}.png"
    c.drawImage(icon, 48, top - 61, 54, 54, mask="auto")
    label(117, top - 31, r["title"], 19, "Title")
    label(117, top - 51, r["portions"], 11, "Body", sea)
    label(w - 53, top - 42, str(index + 1).zfill(2), 22, "Title", sea, "right")
    label(48, top - 95, "Składniki", 13, "Title", sea)
    label(294, top - 95, "Przygotowanie", 13, "Title", sea)
    for i, (name, weight, _) in enumerate(r["items"]):
        y = top - 120 - 26 * i
        c.setStrokeColor(HexColor("#84bab3"))
        c.roundRect(49, y - 2, 10, 10, 2, stroke=1, fill=0)
        label(67, y, name, 10.8)
        label(262, y, f"{weight} g", 11, "Title", ink, "right")
    y = top - 120
    for j, instruction in enumerate(r["steps"]):
        rounded(294, y - 4, 17, 17, 8, gold)
        label(302.5, y, str(j + 1), 10, "Title", ink, "mid")
        for line in simpleSplit(instruction, "Body", 11, w - 367):
            label(319, y, line, 11)
            y -= 15
        y -= 8
    assert y > top - 323, (y, top)


for i in range(5):
    label(31, h - 40, "WYSPA ODKRYWCÓW    /    WSPÓLNE GOTOWANIE", 10, "Title", sea)
    label(30, h - 75, "Kuchnia Tosi", 28, "Title")
    label(w - 31, h - 69, f"{i + 1}  /  5", 13, "Title", sea, "right")
    label(
        31,
        h - 99,
        "Postaw miskę na wadze i naciśnij TARA. Przed każdym składnikiem ustaw 0 g.",
        11,
    )
    label(
        31,
        h - 115,
        "Waż jadalne części po obraniu i umyciu. Jajka waż bez skorupek.",
        11,
    )
    dish(2 * i, h - 131)
    dish(2 * i + 1, h - 457)
    label(
        31,
        47,
        "Gotuj z dorosłym. Dorosły kroi i obsługuje gorące naczynia, piekarnik oraz mikser.",
        10.5,
        "Title",
        sea,
    )
    label(
        31,
        30,
        "Umyj ręce i produkty. Sprawdź alergeny. Nie próbuj surowego ciasta ani jajek.",
        10.5,
    )
    c.showPage()
c.save()
