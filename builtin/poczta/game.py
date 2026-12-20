import json
import math
from collections import deque

import pygame as pg

from core.scenes import reward
from core.ui import CORAL, GOLD, INK, MILK, MINT, WHITE, rect

from .czytanie import Reading

ANIMALS = {"S": "sowa", "L": "lisek", "K": "kotek"}
DIR = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def locate(level, symbol):
    return next(
        (x, y)
        for y, row in enumerate(level["water"])
        for x, val in enumerate(row)
        if val == symbol
    )


def water(level, pt):
    x, y = pt
    return 0 <= x < 8 and 0 <= y < 5 and level["water"][y][x] != "#"


def route(level, start):
    target = locate(level, level["name"][0].upper())
    todo = deque([(start, [])])
    seen = {start}
    while todo:
        (x, y), steps = todo.popleft()
        if (x, y) == target:
            return steps
        for dx, dy in DIR.values():
            pt = x + dx, y + dy
            if pt not in seen and water(level, pt):
                seen.add(pt)
                todo.append((pt, steps + [pt]))
    return []


def position(pt):
    return 69 + pt[0] * 92, 151 + pt[1] * 94


def cell(pt):
    return f"cell{pt[0]}{pt[1]}"


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.reading = Reading(ctx, (state or {}).get("reading", {}))
        self.levels = json.loads((ctx.folder / "levels.json").read_text("utf8"))
        self.level = state["level"] if state else 0
        if not 0 <= self.level < len(self.levels):
            raise ValueError("Trasa")
        self.new()
        if state:
            self.pos = tuple(state["pos"])
            self.count = state["count"]
            self.phase = state["phase"]
            if (
                not all(type(v) is int for v in (*self.pos, self.count, self.level))
                or self.phase not in ("word", "sail", "end")
                or not water(self.data, self.pos)
                or not 0 <= self.count <= 2
                or (self.phase == "word") != (self.count < 2)
            ):
                raise ValueError("List")
            if self.phase == "end" and self.pos != self.target:
                raise ValueError("Cel")
            self.xy = position(self.pos)

    def new(self):
        self.data = self.levels[self.level]
        self.phase = "word"
        self.count = 0
        self.pos = locate(self.data, "A")
        self.name = self.data["name"]
        self.target = locate(self.data, self.name[0].upper())
        self.xy = position(self.pos)
        self.way = []
        self.clock = self.wait = self.bump = 0
        self.blocked = None

    def restart_story(self):
        self.level = 0
        self.new()

    def save(self):
        return dict(
            version=2,
            reading=self.reading.save(),
            level=self.level,
            pos=self.pos,
            phase=self.phase,
            count=self.count,
        )

    def report_task(self):
        if self.reading.view:
            return self.reading.report()
        if self.phase != "end":
            return (
                "Sylaby" if self.phase == "word" else "Trasa",
                f"{self.level + 1} • {self.name}",
            )

    def prompt(self):
        if self.reading.view:
            return self.reading.prompt()
        if self.phase == "word":
            return "Ułóż słowo " + self.name.upper(), self.name, self.level % 3 + 1
        if self.phase == "end":
            return (
                "List dostarczony!",
                ("letter", "letter-2", "bonus", "more-list", "more-list", "letter-3")[
                    self.level
                ],
                self.level % 3 + 1,
            )
        return (
            "Zawieź list do zwierzątka",
            ("river", "river-2", "river-3")[self.level % 3],
            self.level % 3 + 1,
        )

    def tip(self):
        if self.reading.view:
            return (
                "syl-pomoc" if self.reading.view == "word" else self.reading.prompt()[1]
            )
        return "sail" if self.phase == "sail" else "tip"

    def update(self, dt):
        if self.reading.view:
            return
        self.clock += dt
        self.bump = max(0, self.bump - dt)
        self.wait = max(0, self.wait - dt)
        still = self.ctx.option("still")
        hazard = locate(self.data, "~")
        self.blocked = (
            hazard
            if not still
            and (self.level >= 3 or not self.ctx.option("easy"))
            and self.clock % 4 < 1.6
            and hazard != self.pos
            else None
        )
        if self.phase != "sail":
            return
        if self.way and not self.wait:
            new = self.way.pop(0)
            if not water(self.data, new) or new == self.blocked:
                self.way = []
                self.bump = 0.55
                self.ctx.miss("sail")
                if not still:
                    tx, ty = position(new)
                    x, y = position(self.pos)
                    self.xy = (x + (tx - x) * 0.35, y + (ty - y) * 0.35)
            else:
                if len(route(self.data, new)) < len(route(self.data, self.pos)):
                    self.ctx.app.progress()
                self.pos = new
                self.wait = 0.26
                if new != self.target and new in [
                    locate(self.data, v) for v in ANIMALS
                ]:
                    self.ctx.miss("sail")
                    self.ctx.guide()
        dest = position(self.pos)
        self.xy = (
            tuple(a + (b - a) * min(1, dt * 14) for a, b in zip(self.xy, dest))
            if not still
            else dest
        )
        if self.pos == self.target and not self.wait:
            self.ctx.result(True)
            self.phase = "end"
            self.ctx.complete(
                self.name if self.level < 3 else self.name + "-2", self.level in (2, 5)
            )

    def direction(self, dx, dy):
        if self.reading.view:
            return False
        if self.phase != "sail":
            return False
        if self.pos != self.target:
            self.way = [(self.pos[0] + dx, self.pos[1] + dy)]
        return True

    def track(self, source, dest):
        if (
            self.phase == "sail"
            and source.startswith("cell")
            and dest.startswith("cell")
        ):
            self.action(dest)
            return True
        return False

    def drag(self, source, dest):
        if (
            self.phase == "sail"
            and source.startswith("cell")
            and dest.startswith("cell")
        ):
            self.action(dest)

    def action(self, k):
        if k == "sylaby" or self.reading.view:
            self.ctx.app.advance_at = None
            self.reading.action(k)
            return
        if self.phase == "end":
            if k == "next" and self.level < len(self.levels) - 1:
                self.level += 1
                self.new()
                self.ctx.checkpoint()
            return
        if self.phase == "word":
            if k == self.data["parts"][self.count]:
                self.ctx.result(True)
                self.count += 1
                if self.count == 2:
                    self.phase = "sail"
                self.ctx.checkpoint()
            else:
                self.ctx.miss("tip", "Wybrano " + k)
                self.bump = 0.6
            return
        if self.pos == self.target:
            return
        if k in DIR:
            self.direction(*DIR[k])
        elif k.startswith("cell"):
            tx, ty = int(k[4]), int(k[5])
            x, y = self.pos
            if x != tx and y != ty:
                # A diagonal points towards the first reachable bend.
                if water(self.data, (tx, y)) and all(
                    water(self.data, (i, y)) for i in range(min(tx, x), max(tx, x) + 1)
                ):
                    ty = y
                else:
                    tx = x
            dx, dy = (tx > x) - (tx < x), (ty > y) - (ty < y)
            self.way = [
                (x + i * dx, y + i * dy)
                for i in range(1, abs(tx - x) + abs(ty - y) + 1)
            ]

    def draw(self, u):
        if self.reading.view:
            self.reading.draw(u)
            return
        if self.phase == "word":
            u.bg("sea")
            u.panel(512, 268, 687, 233)
            u.button("sylaby", 164, 138, 280, 72, "Więcej sylab", "grid", MINT)
            u.pic("letter", 315, 276, 208)
            u.pic(self.name, 315, 261, 143)
            for i, part in enumerate(self.data["parts"]):
                x = 531 + i * 179
                u.panel(x, 260, 149, 112, MINT if i < self.count else WHITE)
                u.text(
                    part
                    if i < self.count or (self.level < 3 and self.ctx.option("easy"))
                    else "…",
                    x,
                    260,
                    46,
                    INK if i < self.count else "#8199a4",
                )
            u.text("+", 621, 257, 36)
            choices = self.data["parts"] + self.data["extra"]
            order = [[2, 0, 3, 1], [1, 2, 0, 3], [3, 0, 1, 2]][
                (self.level + int(self.level >= 3)) % 3
            ]
            for i, index in enumerate(order):
                part = choices[index]
                if part not in self.data["parts"][: self.count]:
                    u.button(
                        part,
                        211 + i * 200,
                        491,
                        172,
                        111,
                        part,
                        fill=GOLD if not self.bump else MILK,
                        size=42,
                    )
            u.hint(self.data["parts"][self.count])
        elif self.phase == "end":
            u.bg("sea")
            u.pic(self.name, 516, 276 + 12 * math.sin(4 * u.t), 260)
            u.pic("letter", 619, 323 + 20 * math.sin(4 * u.t), 122)
            u.pic("boat", 225, 345, 151)
            u.button("sylaby", 164, 138, 280, 72, "Więcej sylab", "grid", MINT)
            reward(
                u,
                "Ozdoba zdobyta! Nowe trasy otwarte!"
                if self.level == 2
                else self.name.capitalize() + " ma już swój list!",
                self.level == len(self.levels) - 1,
            )
        else:
            self.river(u)

    def river(self, u):
        u.bg("river")
        u.panel(391, 338, 744, 474, "#a4d75e", 33)
        for thickness, col in [(90, "#f8e69c"), (76, "#2ab9cf")]:
            for y, row in enumerate(self.data["water"]):
                for x, s in enumerate(row):
                    a, b = position((x, y))
                    if s == "#":
                        continue
                    for dx, dy in [(1, 0), (0, 1)]:
                        if water(self.data, (x + dx, y + dy)):
                            pg.draw.line(
                                u.screen,
                                col,
                                (a, b),
                                position((x + dx, y + dy)),
                                thickness,
                            )
                    pg.draw.circle(u.screen, col, (a, b), thickness // 2)
        for y, row in enumerate(self.data["water"]):
            for x, s in enumerate(row):
                pt = (x, y)
                a, b = position(pt)
                u.hit(cell(pt), a, b, 88, 88)
                if s == "#":
                    if (x + y * 5) % 4:
                        u.pic("tree", a - 10, b, 68 + (x * 3 + y * 17) % 19)
                        u.pic("tree", a + 18, b + 13, 45)
                        continue
                    for i, j, z in [(0, 3, 18), (14, 10, 12), (-14, 12, 10)]:
                        pg.draw.circle(u.screen, "#72ac64", (a + i, b + j), z)
                        pg.draw.circle(u.screen, "#8ac675", (a + i, b + j - 5), z - 3)
                elif s in ANIMALS:
                    pg.draw.circle(u.screen, MILK, (a, b), 42)
                    u.pic(ANIMALS[s], a, b + 3 * math.sin(u.t * 2 + x), 81)
                elif s == "B":
                    for i in range(-2, 3):
                        u.panel(a + i * 17, b, 17, 75, "#efab59", 4, "#733d32", 1)
                else:
                    for i in range(3):
                        pg.draw.arc(
                            u.screen,
                            "#acfff7",
                            rect(
                                a - 19 + i * 16, b + 9 * math.sin(2 * u.t + x), 18, 10
                            ),
                            3.14,
                            6.25,
                            2,
                        )
                if (
                    s == "~"
                    and (self.level >= 3 or not self.ctx.option("easy"))
                    and not self.ctx.option("still")
                    and pt != self.pos
                ):
                    offset = (
                        0
                        if self.blocked
                        else 47 * math.sin((self.clock % 4 - 1.6) * math.pi / 2.4)
                    )
                    u.panel(a, b - offset, 58, 22, "#aa5d30", 10, "#6b3927", 1)
        if self.bump:
            pg.draw.circle(u.screen, CORAL, position(self.pos), 40, 6)
        u.pic("boat", *self.xy, 76)
        u.panel(891, 215, 223, 227)
        u.text("Adresat", 891, 131, 23)
        u.pic(self.name, 891, 204, 135)
        u.text(self.name.upper(), 891, 292, 26)
        for name, (dx, dy) in DIR.items():
            u.button(name, 891 + dx * 77, 461 + dy * 76, 68, 68, icon=name, fill=GOLD)
        u.pic("letter", 891, 461, 61)
        u.button("sylaby", 891, 350, 215, 65, "Sylaby", "grid", MINT)
        path = route(self.data, self.pos)
        if path and self.blocked != path[0]:
            u.hint(cell(path[0]))
