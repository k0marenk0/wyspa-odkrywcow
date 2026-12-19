import json

import pygame as pg

from core.scenes import reward
from core.ui import CORAL, GOLD, INK, MINT, WHITE

DEN = [1, 2, 5, 10, 20, 50, 100]


def money(u, v, x, y, z):
    if v >= 10:
        u.panel(
            x,
            y,
            int(z * 1.52),
            z,
            {10: "#c9b894", 20: "#ffafa1", 50: "#9acdfa", 100: "#8cddb0"}[v],
            9,
        )
        u.pic("star", x - int(z * 0.51), y, int(z * 0.36))
        u.text(str(v), x + int(z * 0.16), y, int(z * 0.52))
    else:
        for i, col in enumerate(
            (INK, GOLD if v == 2 else "#cedbe4", "#dee8ed" if v != 5 else GOLD)
        ):
            pg.draw.circle(u.screen, col, (x, y), int(z * (0.5, 0.46, 0.34)[i]))
        u.text(v, x, y, int(z * 0.51))


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.rows = json.loads((ctx.folder / "levels.json").read_text())
        self.i = (state or {}).get("i", 0)
        self.new()
        if state:
            self.phase = state["phase"]
            self.cart = state["cart"]
            self.paid = state["paid"]
            self.bad = state["bad"]
            if self.phase not in (
                "which",
                "compare",
                "choose",
                "sum",
                "cash",
                "change",
                "correct",
            ) or any(v not in DEN for v in self.paid):
                raise ValueError()

    def new(self):
        row = self.rows[self.i]
        self.kind, self.amount = row[:2]
        self.phase = {
            "Nominały": "which",
            "Rozmienianie": "compare",
            "Koszyk": "choose",
            "Reszta": "choose",
        }[self.kind]
        self.cart = []
        self.paid = []
        self.bad = False
        self.prices = [[1, 2, 3, 4], [2, 4, 5, 7], [5, 7, 9, 10]][(self.i - 14) % 3]
        self.den = DEN if self.phase != "compare" else [row[2]]

    def save(self):
        return dict(
            i=self.i, phase=self.phase, paid=self.paid, cart=self.cart, bad=self.bad
        )

    def update(self, dt):
        pass

    @property
    def skill(self):
        return {"sum": "Dodawanie cen", "cash": "Zapłata"}.get(self.phase, self.kind)

    @property
    def total(self):
        return sum(self.prices[i] for i in self.cart)

    @property
    def target(self):
        return (
            self.amount - self.total
            if self.phase == "change"
            else self.total
            if self.phase == "cash"
            else self.amount
        )

    def prompt(self):
        return (
            {
                "which": "Znajdź podany nominał",
                "compare": "Rozmień na mniejsze",
                "choose": "Wybierz dwa produkty",
                "sum": "Ile razem?",
                "cash": "Zapłać dokładnie",
                "change": "Wydaj resztę",
                "correct": "Brawo!",
            }[self.phase]
            + f"   •   {self.i + 1}/20",
            "money" + str(self.amount) if self.phase == "which" else self.phase,
            1 if self.i < 7 else 2 if self.i < 14 else 3,
        )

    def tip(self):
        return self.prompt()[1]

    def action(self, k):
        if k == "next" and self.phase == "correct" and self.i < 19:
            self.i += 1
            self.new()
        elif k.startswith("item"):
            i = int(k[4:])
            self.cart.append(i)
            self.ctx.app.progress()
            if len(self.cart) == 2:
                self.phase = "sum"
        elif k.startswith("sum"):
            if int(k[3:]) != self.total:
                self.bad = True
                self.ctx.miss(detail="Wybrano " + k[3:] + " zł")
                return
            self.ctx.result(True)
            self.phase = "cash" if self.kind == "Koszyk" else "change"
            self.bad = False
        elif k == "undo" and self.paid:
            self.paid.pop()
            self.bad = False
        elif k.startswith("val") or k == "ok":
            if k != "ok" and self.phase != "which":
                self.paid.append(int(k[3:]))
                if sum(self.paid) <= self.target:
                    self.ctx.app.progress()
                self.bad = False
            else:
                if (int(k[3:]) if k != "ok" else sum(self.paid)) != self.target:
                    self.bad = True
                    self.ctx.miss(
                        detail="Podano "
                        + str(int(k[3:]) if k != "ok" else sum(self.paid))
                        + " zł"
                    )
                    return
                self.ctx.result(True)
                self.phase = "correct"
                self.ctx.complete(self.i, self.i == 19)
        self.ctx.checkpoint()

    def draw(self, u):
        u.bg("day")
        if self.phase == "correct":
            u.pic("otter", 512, 256, 245)
            reward(u, "Wszystko się zgadza!", self.i == 19)
            return
        u.panel(512, 266, 980, 338)
        if self.phase == "choose":
            for i, price in enumerate(self.prices):
                x = 170 + i * 228
                if i not in self.cart:
                    u.button("item" + str(i), x, 262, 199, 254, fill=WHITE)
                else:
                    u.panel(x, 262, 199, 254, MINT)
                u.pic(["apple", "pear", "card-book", "card-ball"][i], x, 225, 129)
                u.text(f"{price} zł", x, 347, 34)
            u.hint("item" + str(next(i for i in range(4) if i not in self.cart)))
            return
        if self.phase == "sum":
            u.text(
                " + ".join(str(self.prices[i]) + " zł" for i in self.cart) + " = ?",
                512,
                198,
                49,
            )
            for i in range(3):
                n = self.total + (i + self.total) % 3 - 1
                u.button(
                    "sum" + str(n),
                    278 + i * 234,
                    329,
                    197,
                    107,
                    f"{n} zł",
                    fill=GOLD,
                    size=36,
                )
            u.hint("sum" + str(self.total))
        else:
            if self.phase == "change":
                u.text(
                    f"Cena • {self.total} zł      Zapłacono • {self.amount} zł",
                    512,
                    156,
                    34,
                )
                money(u, self.amount, 512, 246, 79)
            elif self.phase == "compare":
                money(u, self.amount, 383, 193, 101)
                u.text("=   ? zł", 616, 193, 46)
            else:
                u.text(f"{self.target} zł", 512, 200, 70)
            for i, v in enumerate(self.paid[-10:]):
                money(
                    u,
                    v,
                    512 + int((i - (min(10, len(self.paid)) - 1) / 2) * 93),
                    346,
                    55,
                )
            if self.phase != "which":
                u.button("ok", 870, 232, 180, 69, "Sprawdź", fill=MINT)
                if self.paid:
                    u.button("undo", 122, 232, 105, 69, icon="undo", fill=CORAL)
            for i, v in enumerate(self.den):
                x = 512 + (i - len(self.den) // 2) * 140
                if len(self.paid) < 50:
                    u.button("val" + str(v), x, 527, 130, 100, fill=WHITE)
                    money(u, v, x, 527, 75)
            diff = self.target - sum(self.paid)
            u.hint(
                "undo"
                if diff < 0 or len(self.paid) >= 50 and diff
                else "ok"
                if not diff
                else "val" + str(max(v for v in self.den if v <= diff))
            )
        if self.paid:
            u.text(f"Na tacy • {sum(self.paid)} zł", 512, 286, 21)
        if self.bad:
            u.text("Spróbuj jeszcze raz", 512, 406, 23, "#9f3328")
