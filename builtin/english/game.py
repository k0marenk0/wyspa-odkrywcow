import json
import random

import pygame as pg

from core.scenes import reward
from core.ui import GOLD, INK, MINT, WHITE

from .atlas import Atlas

COLORS = dict(
    red="#ed4643",
    blue="#2074dc",
    green="#23ae5f",
    black="#181829",
    white="#ffffff",
    yellow="#ffcf18",
)
NUM = "zero one two three four five six seven eight nine ten".split()


def picture(u, value, x, y, size):
    words = value.split()
    if value in COLORS:
        pg.draw.circle(u.screen, INK, (x, y), size // 2)
        pg.draw.circle(u.screen, COLORS[value], (x, y), size // 2 - 3)
    elif value in NUM:
        u.text(NUM.index(value), x, y, size)
    elif len(words) == 2 and words[0] in COLORS:
        col = COLORS[words[0]]
        if words[1] == "ball":
            pg.draw.circle(u.screen, col, (x, y), size // 2)
        else:
            u.panel(x, y, size - 16, size, col, 9)
            u.panel(x, y + size // 2 - 9, size - 20, 14, WHITE, 6)
    elif words[0] in NUM:
        count = NUM.index(words[0])
        for i in range(count):
            u.pic(
                "star" if "star" in value else "apple",
                x + (i - (count - 1) / 2) * 52,
                y,
                54,
            )
    elif value.islower() and len(value) > 1:
        u.pic("card-" + value, x, y, size)
    else:
        u.text(value, x, y, 76, width=172)


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        state = state or {}
        self.view = state.get("view", "classic")
        self.atlas = Atlas(ctx, state)
        if self.view not in (
            "classic",
            "menu",
            "places",
            "learn",
            "quiz",
            "again",
            "end",
        ):
            raise ValueError("Lekcja")
        self.rows = json.loads((ctx.folder / "levels.json").read_text())
        self.i = (state or {}).get("i", 0)
        self.echo = (state or {}).get("echo", False)
        if not 0 <= self.i < len(self.rows):
            raise ValueError()
        self.setup()

    def setup(self):
        self.skill, self.voice, self.text, self.answer, options = self.rows[self.i]
        self.options = random.Random(self.i + 73).sample(options, len(options))
        self.bad = None

    def restart_story(self):
        self.view = "classic"
        self.i = 0
        self.echo = False
        self.setup()

    def save(self):
        return dict(
            version=2, i=self.i, echo=self.echo, view=self.view, **self.atlas.save()
        )

    def report_task(self):
        if self.view == "classic" and not self.echo:
            return self.skill, self.text
        if self.view == "quiz":
            return self.atlas.group["title"], self.atlas.card[0]

    def update(self, dt):
        self.atlas.elapsed += dt

    def prompt(self):
        if self.view != "classic":
            return self.atlas.prompt(self.view)
        if self.echo:
            return ("Powtórz jak echo lub idź dalej", self.voice, 3)
        return (
            f"{self.skill}   •   {self.i + 1} / {len(self.rows)}",
            self.voice,
            1 if self.i < 33 else 2 if self.i < 85 else 3,
        )

    def tip(self):
        if self.view != "classic":
            return self.prompt()[1]
        return self.voice

    def action(self, k):
        if k.startswith("classic:"):
            self.view = "classic"
            self.i = (0, 33, 85)[int(k[8:])]
            self.echo = False
            self.setup()
            self.ctx.checkpoint()
            return
        if k == "menu" or self.view != "classic":
            self.view = self.atlas.action(self.view, k)
            if self.view == "end":
                self.ctx.complete(
                    "atlas-" + self.atlas.card[3],
                    len(self.atlas.done)
                    == sum(len(t["cards"]) for t in self.atlas.topics),
                )
            else:
                self.ctx.checkpoint()
            return
        if k == "hear":
            self.ctx.say(self.voice)
        elif self.echo:
            if k == "next" and self.i + 1 < len(self.rows):
                self.i += 1
                self.echo = False
                self.setup()
                self.ctx.checkpoint()
        elif k.startswith("pick"):
            value = self.options[int(k[4:])]
            if value == self.answer:
                self.ctx.result(True)
                self.echo = True
                if self.i in (32, 84, 94):
                    self.ctx.complete(self.i, self.i == 94)
                else:
                    self.ctx.checkpoint()
            else:
                self.bad = value
                self.ctx.miss(self.voice, "Wybrano " + value)

    def draw(self, u):
        if self.view != "classic":
            self.atlas.draw(u, self.view)
            return
        u.bg("sea")
        u.button(
            "menu",
            132,
            159 if self.i != 94 or not self.echo else 260,
            215,
            78,
            "Lekcje",
            "grid",
            MINT,
            25,
        )
        if self.echo:
            u.panel(512, 249, 563, 281)
            if 33 <= self.i < 85:
                u.text(self.answer.upper() + "   " + self.answer.lower(), 512, 208, 99)
            else:
                picture(u, self.answer, 512, 204, 135)
            u.text(self.text, 512, 325, 38, width=521)
            if self.i == len(self.rows) - 1:
                reward(u, "Brawo! Cała wyprawa za tobą!", True)
            else:
                u.button("hear", 335, 484, 310, 82, "Posłuchaj", "sound", GOLD)
                u.button("next", 687, 484, 310, 82, "Dalej", "right", MINT)
                u.hint("next")
            return
        u.button("hear", 512, 177, 308, 90, "Posłuchaj", "sound", GOLD)
        u.panel(512, 265, 695, 64)
        muted = not self.ctx.option("voice") or not self.ctx.app.sound.ok
        u.text(
            self.text
            if muted
            else "Posłuchaj i wybierz"
            if not self.bad
            else "Spróbuj jeszcze raz",
            512,
            265,
            28,
        )
        n = len(self.options)
        for i, value in enumerate(self.options):
            x = 512 + int((i - (n - 1) / 2) * min(235, 990 // n))
            k = "pick" + str(i)
            u.button(
                k,
                x,
                438,
                min(212, 990 // n - 12),
                203,
                fill="#ffd4bc" if value == self.bad else WHITE,
            )
            picture(u, value, x, 438, 123)
            if value == self.answer:
                u.hint(k)
