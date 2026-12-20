"""Listy z obrazkami. Kolejność kart i układanie także z powtarzaną sylabą."""

import json
import random

from core.ui import BLUE, GOLD, INK, MILK, MINT, WHITE, stamp

NAMES = ["Dwie sylaby", "Trzy sylaby", "Sz, cz i przyjaciele", "Długie słowa"]


class Reading:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.words = json.loads((ctx.folder / "sylaby.json").read_text("utf8"))
        self.done = set(state.get("done", []))
        self.view = state.get("view", "")
        self.gap = state.get("gap", False)
        self.i = state.get("i", 0)
        self.count = state.get("count", 0)
        if (
            self.view not in ("", "choose", "word", "win", "finish")
            or not 0 <= self.i < len(self.words)
            or not 0 <= self.count <= len(self.parts)
        ):
            raise ValueError("Sylaby")
        self.layout()

    @property
    def parts(self):
        return self.words[self.i]["parts"]

    @property
    def token(self):
        return ("gap" if self.gap else "full") + str(self.i)

    @property
    def missing(self):
        return (self.i * 7 + 1) % len(self.parts)

    def layout(self):
        rng = random.Random(631 + self.i + int(self.gap) * 72)
        self.bad = None
        self.target = [self.parts[self.missing]] if self.gap else self.parts
        pool = sorted(set(p for w in self.words for p in w["parts"]) - set(self.parts))
        similar = [p for p in pool if any(p[0] == q[0] for q in self.parts)]
        self.choices = list(dict.fromkeys(self.target))
        while len(self.choices) < max(4, min(6, len(self.target) + 2)):
            q = rng.choice(similar or pool)
            self.choices.append(q)
            if q in similar:
                similar.remove(q)
            pool.remove(q)
        rng.shuffle(self.choices)

    def save(self):
        return dict(
            i=self.i,
            count=self.count,
            view=self.view,
            gap=self.gap,
            done=sorted(self.done),
        )

    def prompt(self):
        if self.view == "choose":
            return "Poczta • czytamy sylabami", "syl-wybor", 1
        if self.view == "finish":
            return "Wszystkie listy gotowe!", "syl-brawo", 3
        if self.view == "win":
            return "Brawo! Przeczytaj ze mną", "dziel" + str(self.i), 3
        return (
            ("Uzupełnij słowo" if self.gap else "Ułóż słowo")
            + f"  •  {self.i % 12 + 1} / 12",
            "czytaj" + str(self.i),
            2,
        )

    def report(self):
        if self.view == "word":
            return (
                "Brakująca sylaba" if self.gap else "Składanie sylab",
                "-".join(self.parts),
            )

    def start(self, i):
        self.view = "word"
        self.i = i
        self.count = 0
        self.layout()

    def action(self, k):
        if k == "sylaby":
            self.view = "choose"
        elif k == "mail":
            self.view = ""
        elif k.startswith("set:"):
            _, mode, i = k.split(":")
            self.gap = mode == "gap"
            start = int(i) * 12
            self.start(
                next(
                    (
                        j
                        for j in range(start, start + 12)
                        if mode + str(j) not in self.done
                    ),
                    start,
                )
            )
        elif k == "split":
            self.ctx.say("dziel" + str(self.i))
        elif k == "whole":
            self.ctx.say("czytaj" + str(self.i))
        elif self.view == "word" and k.startswith("part:"):
            part = k[5:]
            if part == self.target[self.count]:
                self.count += 1
                self.bad = None
                self.ctx.app.progress()
                if self.count == len(self.target):
                    self.ctx.result(True)
                    self.done.add(self.token)
                    self.view = "win"
                    self.ctx.app.sound.effect("win")
            else:
                self.bad = part
                self.ctx.miss(detail="Wybrano " + part)
        elif self.view == "win" and k == "read-next":
            if self.i % 12 == 11:
                self.view = "finish"
            else:
                self.start(self.i + 1)
        self.ctx.checkpoint()

    def draw(self, u):
        u.bg("sea")
        if self.view == "choose":
            u.button("mail", 139, 139, 220, 72, "Poczta", "left")
            u.text("Ułóż słowo", 451, 139, 30, MILK, 250, 3)
            u.text("Co zniknęło?", 799, 139, 30, MILK, 252, 3)
            for i, title in enumerate(NAMES):
                y = 232 + i * 96
                u.panel(152, y, 273, 81)
                u.text(title, 152, y, 23, INK, 252)
                for j, mode in enumerate(("full", "gap")):
                    x = 466 + j * 352
                    n = sum(
                        mode + str(k) in self.done for k in range(i * 12, i * 12 + 12)
                    )
                    u.button(f"set:{mode}:{i}", x, y, 329, 81, fill=MINT if j else GOLD)
                    u.pic(stamp(self.words[12 * i + 2 * j]["icon"]), x - 113, y, 69)
                    u.text(f"{n} / 12", x, y, 26)
                    u.pic("star" if n == 12 else "play", x + 115, y, 43)
            return
        if self.view == "finish":
            u.pic("otter", 507, 258, 283)
            u.pic("letter", 569, 330, 136)
            u.button("sylaby", 508, 500, 394, 87, "Kolejne słowa", "grid", GOLD)
            return
        win = self.view == "win"
        u.button("sylaby", 143, 142, 234, 72, "Zestawy", "grid", GOLD)
        u.button("whole", 512, 142, 252, 72, "Słowo", "sound", MILK)
        u.button("split", 866, 142, 271, 72, "Sylabami", "sound", MINT, 22)
        u.panel(512, 308, 952, 223)
        u.pic(stamp(self.words[self.i]["icon"]), 163, 307, 187)
        n = len(self.parts)
        step = min(171, 665 // n)
        for j, part in enumerate(self.parts):
            x = 611 + (j - (n - 1) / 2) * step
            shown = (
                win
                or (self.gap and j != self.missing)
                or not self.gap
                and (j < self.count or self.i < 6 and self.ctx.option("easy"))
            )
            filled = win or (not self.gap and j < self.count)
            u.panel(x, 289, step - 16, 95, MINT if filled else WHITE)
            u.text(
                part if shown else "?",
                x,
                290,
                39,
                INK if filled or self.gap else "#627a91",
                step - 25,
            )
        u.text(
            "".join(self.parts)
            if win
            else "Której sylaby brakuje?"
            if self.gap
            else "Wybierz sylaby od lewej.",
            605,
            378,
            29,
            BLUE,
            647,
        )
        if win:
            u.button("read-next", 512, 513, 306, 86, "Dalej", "right", MINT)
            return
        step = min(209, 975 // len(self.choices))
        for j, part in enumerate(self.choices):
            x = 512 + step * (j - (len(self.choices) - 1) / 2)
            u.button(
                "part:" + part,
                x,
                514,
                step - 16,
                106,
                part,
                fill=GOLD if self.bad != part else "#ffd1b4",
                size=37,
            )
        u.hint("part:" + self.target[self.count])
