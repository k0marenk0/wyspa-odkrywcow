import json
import math
import random

import pygame as pg

from core.scenes import reward
from core.ui import BLUE, CORAL, GOLD, INK, MILK, MINT, WHITE

VALUES = ((1,), (1, 2), (1, 2, 5))


def tilt(amount, target):
    return min(32, max(-32, (amount - target) * 13))


def possible(target, values, slots=9):
    sums = {0}
    for _ in range(slots):
        sums |= {n + v for n in sums for v in values}
    return target in sums


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.levels = json.loads((ctx.folder / "levels.json").read_text("utf8"))
        self.chosen = None
        self.attempts = 0
        if state is None:
            self.order = 0
            self.new()
        else:
            self.order, self.step, self.goals, self.items = map(
                state.__getitem__, ("order", "step", "goals", "items")
            )
            if not (
                all(
                    type(v) is int
                    for v in (self.order, self.step, *self.goals, *self.items)
                )
                and 0 <= self.order < len(self.levels)
                and 0 <= self.step <= 3
                and len(self.goals) == 3
                and all(
                    value in self.levels[self.order][k]
                    for k, value in zip(("fruit", "mass", "price"), self.goals)
                )
                and isinstance(self.items, list)
                and len(self.items) <= 9
                and all(v in VALUES[self.step] for v in self.items)
            ):
                raise ValueError("Stan targu")
        self.balance = tilt(sum(self.items), self.goals[1])

    def new(self):
        self.step = 0
        self.items = []
        self.goals = [
            random.choice(self.levels[self.order][k])
            for k in ("fruit", "mass", "price")
        ]

    def save(self):
        return dict(
            version=1,
            order=self.order,
            step=self.step,
            goals=self.goals,
            items=self.items,
        )

    def update(self, dt):
        end = tilt(sum(self.items), self.goals[1])
        self.balance += (end - self.balance) * (
            1 if self.ctx.option("still") else min(1, dt * 10)
        )

    @property
    def goal(self):
        return self.goals[self.step]

    @property
    def diff(self):
        return self.goal - sum(self.items)

    def prompt(self):
        stage = self.order % 3 + 1
        if self.step == 3:
            return (
                "Prowiant na pokładzie!",
                ("packed", "packed-2", "bonus", "more", "more", "packed-3")[self.order],
                stage,
            )
        if self.chosen:
            return ("Połóż na kropkach", "place", stage)
        if self.diff < 0:
            return ("Zdejmij ostatnią rzecz", self.tip(), stage)
        if not self.diff:
            return (
                "Zgadza się! Potwierdź",
                ("ready", "ready-2", "ready-3")[self.step],
                stage,
            )
        return [
            (
                "Włóż owoce do koszyka",
                ("pack", "pack-2", "pack-3", "new-apple", "new-pear", "new-apple")[
                    self.order
                ],
            ),
            ("Wyrównaj szalki wagi", "weigh"),
            (f"Zapłać {self.goals[2]} zł", "zl" + str(self.goals[2])),
        ][self.step] + (stage,)

    def prompt_delay(self, previous):
        # Don't interrupt a sentence on every tap or repeat the price after
        # every coin. The speaker button always gives the current instruction.
        if self.chosen:
            return 1.25
        if previous[1] == "place" and self.step < 3 and self.diff > 0:
            return None
        return 0

    def tip(self):
        if self.step == 3:
            return "next" if self.order < len(self.levels) - 1 else "again"
        if self.diff < 0:
            return "less" if self.step == 2 else "remove"
        return "place" if self.chosen else "tip"

    def drag(self, source, dest):
        if source.startswith("v") and dest == "tray":
            self.chosen = int(source[1:])
            self.action("tray")

    def action(self, k):
        if self.step == 3:
            if k == "next" and self.order < len(self.levels) - 1:
                self.order += 1
                self.new()
                self.ctx.checkpoint()
            return
        if k.startswith("v"):
            self.chosen = int(k[1:])
        elif k == "undo" and self.items:
            self.chosen = None
            self.items.pop()
            if self.attempts >= 2:
                self.ctx.assist()
                self.attempts = 0
        elif k == "tray":
            if self.chosen and len(self.items) < 9:
                self.items.append(self.chosen)
                self.chosen = None
                if self.diff < 0:
                    self.ctx.miss("remove", f"Suma {sum(self.items)}")
                    self.attempts += 1
                else:
                    self.ctx.app.progress()
            elif not self.chosen and self.items:
                self.items.pop()
                if self.attempts >= 2:
                    self.ctx.assist()
                    self.attempts = 0
            else:
                self.ctx.miss()
        elif k == "ok" and not self.diff:
            self.ctx.result(True)
            self.items = []
            self.chosen = None
            self.attempts = 0
            self.step += 1
            if self.step == 3:
                self.ctx.complete(self.order + 1, self.order in (2, 5))
            else:
                self.ctx.checkpoint()

    def token(self, u, x, y, size, value):
        name = [("apple", "pear", "apple")[self.order % 3], "weight", "coin"][self.step]
        u.pic(name, x, y, size)
        if self.step:
            u.text(
                str(value) if self.step == 1 else f"{value} zł",
                x,
                y + size * (0.12 if self.step == 1 else 0),
                int(size * 0.34),
                WHITE if self.step == 1 else INK,
                int(size * 0.65),
            )

    def draw(self, u):
        def kitchen():
            if "kuchnia" in self.ctx.app.catalog:
                u.button(
                    "@start:kuchnia",
                    164,
                    132,
                    294,
                    69,
                    "Waga w kuchni",
                    self.ctx.app.catalog["kuchnia"]["image"],
                    MINT,
                    23,
                )

        if self.step == 3:
            u.bg("sea")
            kitchen()
            u.pic("boat", 514, 270 + math.sin(2 * u.t) * 5, 302)
            for i in range(self.order % 3 + 1):
                u.pic("box", 418 + i * 83, 316 + math.sin(2 * u.t) * 5, 74)
            reward(
                u,
                (
                    "Pierwsza paczka na łódce!",
                    "Druga paczka gotowa!",
                    "Ozdoba zdobyta! Przed tobą trudniejszy rejs.",
                    "Czwarta paczka gotowa!",
                    "Jeszcze tylko jedna paczka!",
                    "Cały prowiant spakowany!",
                )[self.order],
                self.order == len(self.levels) - 1,
            )
            return
        u.bg("day")
        left, right = 280, 744
        d = round(self.balance) if self.step == 1 else 0
        if self.step == 1:
            kitchen()
            pg.draw.polygon(u.screen, INK, [(476, 407), (512, 185), (550, 407)])
            pg.draw.line(u.screen, INK, (left, 186 - d), (right, 186 + d), 15)
            pg.draw.line(u.screen, GOLD, (left, 186 - d), (right, 186 + d), 6)
            pg.draw.circle(u.screen, INK, (512, 186), 17)
            pg.draw.circle(u.screen, GOLD, (512, 186), 11)
            for x, dy in [(left, -d), (right, d)]:
                pg.draw.lines(
                    u.screen,
                    INK,
                    False,
                    [(x - 141, 335 + dy), (x, 186 + dy), (x + 141, 335 + dy)],
                    6,
                )
                u.panel(x, 336 + dy, 318, 19, GOLD, 9)
            u.pic("box", left, 271 - d, 113)
            u.panel(left, 284 - d, 57, 51)
            u.text(self.goal, left, 284 - d, 31)
        else:
            u.pic("otter", 505, 161 + math.sin(u.t * 2) * 4, 150)
            u.panel(left, 267, 300, 210)
            if self.step == 0:
                u.text("Lista", left, 194, 27)
                for i in range(self.goal):
                    self.token(
                        u,
                        left
                        + ((i % 3) - (min(3, self.goal - i // 3 * 3) - 1) / 2) * 70,
                        249 + i // 3 * 69,
                        68,
                        1,
                    )
            else:
                u.pic("basket", left, 239, 125)
                u.text(f"{self.goal} zł", left, 323, 45)
            u.panel(right, 277, 327, 191, "#fff0c1", 37)
            if not self.step:
                u.pic("basket", right, 154, 116)
        ty = 277 + d
        u.hit("tray", right, ty, 313, 152 if self.step == 1 else 192)
        if not self.items or self.chosen:
            cy = ty if not self.items else ty - 56
            for i in range(-1, 2):
                pg.draw.circle(u.screen, INK, (right + i * 34, cy), 11)
                pg.draw.circle(u.screen, GOLD, (right + i * 34, cy), 8)
        for i, v in enumerate(self.items):
            row = i // 5
            size = 56
            x = right + ((i % 5) - (min(5, len(self.items) - row * 5) - 1) / 2) * 55
            self.token(
                u, x, ty + (row - 0.5) * 53 if len(self.items) > 5 else ty, size, v
            )
        u.panel(512, 410, 660, 64)
        for i in range(self.goal if self.order < 3 else 0):
            x = 358 + i * 37
            pg.draw.circle(u.screen, INK, (x, 410), 13)
            pg.draw.circle(
                u.screen, MINT if i < sum(self.items) else WHITE, (x, 410), 10
            )
            if i < sum(self.items):
                u.pic("check", x, 410, 19)
        u.text(
            "Razem"
            if self.order < 3
            else f"Razem   {sum(self.items)}   z   {self.goal}",
            263 if self.order < 3 else 455,
            410,
            26,
        )
        u.text(
            ("+" + str(self.diff) if self.diff > 0 else str(self.diff))
            if self.diff and self.order < 4
            else (
                "Brawo!"
                if not self.diff
                else ("Za dużo" if self.diff < 0 else "Za mało")
            ),
            752,
            410,
            26,
            BLUE if self.diff >= 0 else "#962f2a",
        )
        if self.diff < 0:
            for i in range(min(9, -self.diff)):
                pg.draw.circle(u.screen, "#b53a35", (720 + i * 9, 431), 4)
        if self.items:
            u.button("undo", 117, 519, 103, 91, icon="undo", fill=CORAL)
        values = VALUES[self.step]
        if self.diff > 0:
            for i, v in enumerate(values):
                x = 512 + int((i - (len(values) - 1) / 2) * 149)
                u.panel(x, 519, 127, 117, GOLD if v == self.chosen else MILK)
                u.hit("v" + str(v), x, 519, 127, 117)
                self.token(u, x, 519, 96, v)
        if self.diff == 0:
            u.button("ok", 516, 521, 223, 96, "Gotowe", "check", MINT, 27)
            u.hint("ok")
        elif self.diff < 0:
            u.hint("undo")
        elif self.chosen:
            u.hint("tray")
        else:
            u.hint("v" + str(max(v for v in values if v <= self.diff)), "tray")
