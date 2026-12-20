"""Waga elektroniczna i książka kucharska Tosi. Wszystkie masy w gramach."""

import json
import math

import pygame as pg

from core.ui import BLUE, GOLD, INK, MILK, MINT, WHITE, font, rect, stamp

TRAINING = [
    ("mąka pszenna", 100, "🌾"),
    ("woda", 55, "💧"),
    ("olej rzepakowy", 5, "🌻"),
]
PORTIONS = (100, 50, 10, 5, 1)
BOWL = 250
MELON = "#ffb28d"
BERRY = "#923e4a"
DARK = "#14483d"


def background(u):
    s = u.screen
    s.fill("#9ae1d7")
    for x in range(0, 1040, 52):
        pg.draw.rect(s, "#afebe0", (x, 0, 26, 600))
    for j in range(5):
        pg.draw.rect(s, "#b47147", (0, 335 + j * 54, 1024, 54))
        pg.draw.rect(s, "#f1ae72", (0, 335 + j * 54, 1024, 49))
    for x in (4, 1018):
        for i in range(10):
            pg.draw.circle(s, WHITE, (x, i * 50 + 100), 11)


def paragraph(u, words, x, y, w, size):
    lines = []
    for word in words.split():
        if not lines or font(size).size(lines[-1] + " " + word)[0] > w:
            lines.append(word)
        else:
            lines[-1] += " " + word
    for line in lines:
        u.text(line, x, y, size, INK, w)
        y += size + 5
    return y + 10


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.recipes = json.loads((ctx.folder / "levels.json").read_text("utf8"))
        self.done = set()
        self.learned = False
        self.page = 0
        self.reset(-1)
        if state:
            self.done = set(state["done"])
            self.learned = bool(state["learned"])
            self.reset(state["recipe"])
            self.page = state["page"]
            self.phase = state["phase"]
            self.turns = state.get("turns", 0)
            self.i, self.amount, self.reading = (
                state["i"],
                state["amount"],
                state["reading"],
            )
            if not (
                -1 <= self.r < len(self.recipes)
                and 0 <= self.i < len(self.items)
                and 0 <= self.amount <= 2000
                and 0 <= self.reading <= 2000
                and 0 <= self.turns <= 3
                and self.page in (0, 1)
                and self.phase
                in ("book", "intro", "place", "tare", "add", "mix", "end", "steps")
            ):
                raise ValueError("Niepoprawny zapis kuchni")

    def reset(self, r):
        self.r = r
        self.items = self.recipes[r]["items"] if r >= 0 else TRAINING
        self.phase = "place" if r < 0 else "intro"
        self.i = self.amount = self.reading = self.turns = 0
        self.t = 0
        self.message = ""

    def save(self):
        return dict(
            version=1,
            done=sorted(self.done),
            recipe=self.r,
            learned=self.learned,
            i=self.i,
            page=self.page,
            phase=self.phase,
            turns=self.turns,
            amount=self.amount,
            reading=self.reading,
        )

    @property
    def goal(self):
        return self.items[self.i][1]

    @property
    def recipe(self):
        return self.recipes[self.r]

    def report_task(self):
        if self.phase == "add":
            item = self.items[self.i][0]
            return (
                "Waga elektroniczna" if self.r < 0 else "Odmierzanie składników",
                f"{item} • {self.goal} g",
            )
        if self.phase == "tare":
            return ("Tarowanie", "Zerowanie wagi")

    def prompt(self):
        p = self.phase
        title = "Waga elektroniczna" if self.r < 0 else self.recipe["title"]
        if p == "book":
            return "Książka kucharska Tosi", "waga-book", 1
        if p == "intro":
            return title, "waga-przepis" + str(self.r), 1
        if p == "steps":
            return title + " • Z dorosłym", None, 3
        if p == "place":
            return title, "waga-start" if self.r < 0 else "waga-miska", 1
        if p == "tare":
            return (
                "Wyzeruj wagę",
                "waga-tara" if not self.i and self.r < 0 else "waga-zero",
                1,
            )
        if p == "add":
            voice = (
                "waga-nauka" + str(self.i) if self.r < 0 else f"waga-{self.r}-{self.i}"
            )
            return f"{title}   •   {self.i + 1} / {len(self.items)}", voice, 2
        if p == "mix":
            return "Zakręć łyżką trzy razy!", "waga-mix", 3
        return (
            ("Brawo, umiesz ważyć!", "waga-gotowe", 3)
            if self.r < 0
            else ("Brawo! " + title, "waga-finish", 3)
        )

    def tip(self):
        if self.phase == "add":
            return (
                "waga-ok"
                if self.amount == self.goal
                else "waga-plus"
                if self.amount < self.goal
                else "waga-minus"
            )
        return self.prompt()[1]

    def update(self, dt):
        self.t = max(0, self.t - dt)

    def action(self, k):
        p = self.phase
        if k == "book" and self.learned:
            self.phase = "book"
        elif k == "practice":
            self.reset(-1)
        elif p == "book" and k == "flip":
            self.page = 1 - self.page
        elif p == "book" and k.startswith("recipe"):
            self.reset(int(k[6:]))
        elif p == "intro" and k == "start":
            self.phase = "place"
        elif p == "place" and k == "bowl":
            self.reading = BOWL
            self.phase = "tare"
        elif p == "tare" and k == "tare":
            self.ctx.result(True)
            self.phase = "add"
            self.reading = self.amount = 0
            self.message = ""
        elif p == "add" and k.startswith("dose"):
            delta = int(k[4:])
            if not 0 <= self.amount + delta <= 2000:
                return
            prev = abs(self.goal - self.amount)
            self.amount += delta
            self.reading = self.amount
            self.t = 0.4
            if abs(self.goal - self.amount) < prev:
                self.ctx.app.progress()
            else:
                self.ctx.assist()
            self.message = ""
        elif p == "add" and k == "ok":
            if self.amount != self.goal:
                self.message = "Za dużo" if self.amount > self.goal else "Za mało"
                self.ctx.miss(detail=self.message + f" • odważono {self.amount} g")
            else:
                self.ctx.result(True)
                if self.i + 1 < len(self.items):
                    self.i += 1
                    self.phase = "tare"
                    self.amount = 0
                elif self.r < 0:
                    self.learned = True
                    self.phase = "end"
                    self.ctx.complete("waga")
                    return
                else:
                    self.phase = "mix"
        elif p == "mix" and k == "mix":
            self.turns += 1
            self.t = 0.65
            self.ctx.app.progress()
            if self.turns >= 3:
                self.done.add(self.r)
                self.phase = "end"
                self.ctx.complete(
                    "recipe" + str(self.r), len(self.done) == len(self.recipes)
                )
                return
        elif p == "end" and self.r >= 0 and k == "steps":
            self.phase = "steps"
        elif p == "steps" and k == "return":
            self.phase = "end"
        elif k == "again" and self.r >= 0:
            self.reset(self.r)
        else:
            return
        self.ctx.checkpoint()

    def book(self, u):
        for j in range(5):
            n = j + self.page * 5
            r = self.recipes[n]
            x, y = (194 + 318 * j, 208) if j < 3 else (350 + 325 * (j - 3), 402)
            u.button(
                "recipe" + str(n),
                x,
                y,
                299,
                178,
                fill=MILK if n not in self.done else MINT,
            )
            u.pic(stamp(r["icon"]), x, y - 25, 106)
            u.text(r["title"], x, y + 53, 24, INK, 270)
            if n in self.done:
                u.pic("star", x + 110, y - 50, 48)
        u.button("practice", 183, 545, 292, 71, "Nauka ważenia", "undo")
        u.text(f"Przepisy   {len(self.done)} / 10", 500, 545, 26, MILK, 300, 3)
        u.button(
            "flip",
            833,
            545,
            294,
            71,
            "Więcej" if not self.page else "Wstecz",
            "right" if not self.page else "left",
            GOLD,
        )

    def bowl(self, u, x, y, size):
        pg.draw.ellipse(u.screen, INK, rect(x, y, size, 42))
        pg.draw.ellipse(u.screen, "#c7ebf3", rect(x, y, size - 9, 32))
        if self.i or self.amount:
            pg.draw.ellipse(u.screen, "#ffcf6d", rect(x, y + 3, size - 26, 25))
            for j in range(self.i + int(self.amount > 0)):
                cx = x + ((j * 37) % 120 - 55)
                u.pic(stamp(self.items[j][2]), cx, y - 10, 52)
        for col, d in [(INK, 0), ("#45aab5", 5)]:
            pg.draw.polygon(
                u.screen,
                col,
                [
                    (x - size // 2 + d, y + 4),
                    (x + size // 2 - d, y + 4),
                    (x + size // 3, y + 69 - d),
                    (x - size // 3, y + 69 - d),
                ],
            )
        pg.draw.line(u.screen, INK, (x - size // 2, y + 5), (x + size // 2, y + 5), 4)
        for i in range(-2, 3):
            pg.draw.circle(u.screen, MILK, (x + i * 30, y + 31), 7)

    def draw(self, u):
        background(u)
        p = self.phase
        if p == "book":
            self.book(u)
            return
        if p in ("intro", "steps"):
            u.panel(512, 298, 942, 396)
            u.pic(stamp(self.recipe["icon"]), 213, 231, 184)
            u.text(self.recipe["portions"], 213, 372, 23, BLUE, 286)
            u.text("Gotuj z dorosłym", 213, 429, 25, BERRY)
            if p == "intro":
                for j, (name, g, icon) in enumerate(self.items):
                    y = 298 + (j - (len(self.items) - 1) / 2) * 51
                    u.pic(stamp(icon), 402, y, 46)
                    u.text(name, 624, y, 23, INK, 366)
                    u.text(str(g) + " g", 891, y, 25, DARK)
            else:
                y = 139
                for j, step in enumerate(self.recipe["steps"]):
                    y = paragraph(u, f"{j + 1}. {step}", 653, y, 575, 21)
            u.button("book", 231, 546, 312, 71, "Przepisy", "grid")
            u.button(
                "start" if p == "intro" else "return",
                760,
                546,
                337,
                71,
                "Start" if p == "intro" else "Wróć",
                "play" if p == "intro" else "left",
                GOLD,
            )
            return
        if p == "mix":
            u.panel(512, 275, 640, 334)
            a = math.tau * (self.turns / 3 + (self.t if u.t else 0))
            x = 512 + int(math.cos(a) * 83)
            y = 264 + int(math.sin(a) * 11)
            u.pic(stamp("🥄"), x, y - 42, 130)
            self.bowl(u, 512, 263, 312)
            for i in range(3):
                u.pic("star" if i < self.turns else "coin", 431 + 81 * i, 382, 51)
            u.button("mix", 512, 515, 318, 89, "Mieszaj", stamp("🥄"), GOLD, 31)
            u.hint("mix")
            return
        if p == "end":
            u.panel(512, 282, 794, 344)
            u.pic("otter", 308, 255, 225)
            u.pic(stamp(self.recipe["icon"] if self.r >= 0 else "🏆"), 636, 252, 205)
            u.text(
                "Przepisy odblokowane!" if self.r < 0 else "Wszystko odważone!",
                512,
                405,
                31,
                DARK,
            )
            u.button(
                "book",
                512 if self.r < 0 else 204,
                530,
                320,
                78,
                "Przepisy",
                "grid",
                GOLD,
            )
            if self.r >= 0:
                u.button("steps", 525, 530, 282, 78, "Jak zrobić?", stamp("📖"), MINT)
                u.button("again", 829, 530, 265, 78, "Jeszcze raz", "undo")
            return
        u.panel(244, 251, 427, 291)
        name, goal, ico = self.items[self.i]
        if p == "place":
            u.pic("otter", 245, 215, 177)
            u.text("Postaw pustą miskę", 245, 343, 28)
        elif p == "tare":
            u.text("TARA", 245, 164, 45, BLUE)
            u.text("Zostaw miskę na wadze.", 245, 228, 24)
            u.text("Ustaw zero.", 245, 264, 28)
            u.text(str(self.reading) + " g  do  0 g", 245, 337, 37, DARK)
        else:
            u.pic(stamp(ico), 244, 175, 114)
            u.text(name.capitalize(), 244, 252, 29, INK, 381)
            u.text(f"Odważ {goal} g", 244, 304, 37, BLUE)
            diff = self.goal - self.amount
            u.text(
                self.message
                or (
                    f"Dodaj {diff} g"
                    if diff > 0
                    else f"Odejmij {-diff} g"
                    if diff < 0
                    else "W sam raz!"
                ),
                244,
                360,
                24,
                BERRY if diff < 0 else DARK,
            )
        x = 738
        u.panel(x, 321, 462, 147, MELON, 32)
        u.panel(x, 236, 362, 27, WHITE, 12)
        u.panel(x, 318, 360, 91, "#c4f7bd", 13)
        u.text(f"{self.reading} g", x, 317, 57, DARK)
        if p != "place":
            self.bowl(u, x, 152, 232)
            if self.t and u.t:
                u.pic(stamp(ico), x + 118, 122 + (1 - self.t / 0.4) * 32, 46)
        if p == "add":
            for j, v in enumerate(PORTIONS):
                for sign, y in [(1, 456), (-1, 545)]:
                    k = "dose" + str(sign * v)
                    if sign < 0 and self.amount < v:
                        continue
                    u.button(
                        k,
                        94 + j * 153,
                        y,
                        140,
                        74,
                        ("+" if sign == 1 else "−") + str(v) + " g",
                        fill=MINT if sign == 1 else MELON,
                        size=26,
                    )
            u.button(
                "ok", 895, 501, 213, 101, "Gotowe", "check", GOLD if diff else MINT, 24
            )
            if diff:
                v = next(v for v in PORTIONS if v <= abs(diff))
                u.hint("dose" + str(v if diff > 0 else -v))
            else:
                u.hint("ok")
        else:
            if self.learned:
                u.button("book", 235, 502, 287, 85, "Przepisy", "grid")
            key = "tare" if p == "tare" else "bowl"
            u.button(
                key,
                738,
                503,
                351,
                93,
                "TARA • 0 g" if p == "tare" else "Połóż miskę",
                None if p == "tare" else stamp("🥣"),
                GOLD,
                31,
            )
            u.hint(key)
