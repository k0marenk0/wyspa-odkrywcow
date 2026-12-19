import json
import math

import pygame as pg

from core.scenes import reward
from core.ui import CORAL, GOLD, INK, MILK, MINT, WHITE

# Directions are numbered clockwise. The two W terminals belong to one battery.
DIR = ((0, -1), (1, 0), (0, 1), (-1, 0))
EDGES = {
    "L": (3, 0),
    "R": (2, 3),
    "h": (1, 3),
    "H": (1, 3),
    "b": (0, 2),
    "1": (0, 1),
    "2": (1, 2),
    "3": (2, 3),
    "4": (3, 0),
    "S": (1, 3),
}
MOVES = {"_": "H", "H": "_", "1": "2", "2": "3", "3": "4", "4": "1", "s": "S", "S": "s"}


def trace(board):
    x, y, entry = 0, 0, 3
    path = []
    bulb = False
    while 0 <= x < 5 and 0 <= y < 3 and (x, y) not in path:
        tile = board[y][x]
        ports = EDGES.get(tile, ())
        if entry not in ports:
            break
        path.append((x, y))
        bulb |= tile == "b"
        out = ports[1 - ports.index(entry)]
        dx, dy = DIR[out]
        x, y, entry = x + dx, y + dy, (out + 2) % 4
    return path, bulb and (x, y) == (-1, 2), (x, y)


def move(board, x, y):
    board[y][x] = MOVES[board[y][x]]


def key(x, y):
    return f"t{x}{y}"


def point(x, y):
    return 222 + x * 119, 181 + y * 125


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.levels = json.loads((ctx.folder / "levels.json").read_text("utf8"))
        self.level = state["level"] if state else 0
        if not 0 <= self.level < len(self.levels):
            raise ValueError("Poziom")
        self.board = [list(row) for row in self.levels[self.level]]
        if state:
            for y, row in enumerate(self.board):
                for x, t in enumerate(row):
                    value = state["board"][y][x]
                    allowed = "1234" if t.isdigit() else t + MOVES.get(t, "")
                    if value not in list(allowed):
                        raise ValueError("Przewody")
                    row[x] = value
        self.power = bool((state or {}).get("power", True))
        self.failed = False
        self.lit = trace(self.board)[1] and (self.level < 9 or self.power)
        self.timer = 0

    def save(self):
        return dict(version=1, level=self.level, board=self.board, power=self.power)

    def update(self, dt):
        if self.lit:
            self.timer += dt

    def prompt(self):
        if self.lit:
            return (
                "Obwód zamknięty! Latarnia świeci!",
                "closed",
                min(3, self.level // 3 + 1),
            )
        if self.level >= 9:
            if self.power:
                return "Najpierw wyłącz zasilanie", "fix" if self.failed else "off", 3
            if trace(self.board)[1]:
                return "Włącz zasilanie i sprawdź", "on", 3
            return "Połącz przewody bez zasilania", "work", 3
        return [
            ("Wstaw przewód w przerwę", "wire", 1),
            ("Obracaj zakręty", "turn", 2),
            ("Napraw drogę i zamknij włącznik", "switch", 3),
        ][min(2, self.level // 3)]

    def tip(self):
        if self.level >= 9 and (self.power or trace(self.board)[1]):
            return self.prompt()[1]
        path, _, (x, y) = trace(self.board)
        if 0 <= x < 5 and 0 <= y < 3:
            t = self.board[y][x]
            return {"_": "wire", "s": "switch"}.get(t, "turn")
        return "turn"

    def action(self, k):
        if self.lit:
            if k == "next" and self.level < len(self.levels) - 1:
                self.level += 1
                self.power = True
                self.failed = False
                self.lit = False
                self.timer = 0
                self.board = [list(row) for row in self.levels[self.level]]
                self.ctx.checkpoint()
            return
        if self.level >= 9 and k == "power":
            self.power = not self.power
            if self.power:
                if trace(self.board)[1]:
                    self.success()
                else:
                    self.failed = True
                    self.ctx.miss("fix", "Przerwa podczas testu")
            self.ctx.checkpoint()
            return
        if k.startswith("t") and not (self.level >= 9 and self.power):
            x, y = int(k[1]), int(k[2])
            old = trace(self.board)[0]
            move(self.board, x, y)
            path, connected, _ = trace(self.board)
            if connected and self.level < 9:
                self.success()
            elif len(path) > len(old):
                self.ctx.app.progress()
            elif len(path) < len(old):
                self.ctx.miss(self.tip(), "Przerwanie połączenia")
            else:
                self.ctx.assist()

    def success(self):
        self.ctx.result(True)
        self.lit = True
        if self.level % 3 == 2:
            self.ctx.complete(self.level // 3 + 1, self.level in (8, 14))
        else:
            self.ctx.checkpoint()

    def draw(self, u):
        u.bg("night")
        if self.lit and self.level == len(self.levels) - 1:
            yy = 188 + 30 * math.sin(1.7 * u.t)
            pg.draw.polygon(
                u.screen, "#ffdf84", [(759, 227), (0, yy - 67), (0, yy + 87)]
            )
            u.pic("tower", 759, 281, 250)
            for i in range(3):
                x = (
                    (251 + i * 144)
                    if self.ctx.option("still")
                    else 135 + min(1, self.timer / 4) * 176 + i * 128
                )
                u.pic("boat", x, 347 + 9 * math.sin(u.t * 2 + i), 133)
            reward(u, "Łódki bezpiecznie wróciły do portu!", True)
            return
        path, connected, stop = trace(self.board)
        closed = self.lit
        u.panel(412, 306, 762, 376, "#304d69", 30, "#13283d")
        for y in (0, 2):
            a, b = point(0, y)
            pg.draw.line(u.screen, INK, (94, b), (a, b), 27)
            pg.draw.line(u.screen, GOLD if closed else WHITE, (94, b), (a, b), 14)
            pg.draw.line(u.screen, GOLD if closed else WHITE, (94, b), (94, 306), 14)
        u.panel(94, 306, 86, 174, MILK, 18)
        u.panel(94, 307, 64, 126, "#63c7c7", 12)
        u.panel(94, 270, 64, 55, CORAL, 11)
        u.text("+", 94, 268, 42)
        u.text("−", 94, 339, 41)
        for y, row in enumerate(self.board):
            for x, t in enumerate(row):
                a, b = point(x, y)
                if t == ".":
                    for dx in (-20, 20):
                        pg.draw.circle(u.screen, "#426281", (a + dx, b), 7)
                    continue
                movable = (
                    t in MOVES and not closed and (self.level < 9 or not self.power)
                )
                if movable:
                    u.hit(key(x, y), a, b, 111, 113)
                u.panel(a, b, 116, 117, "#b5e7ee" if movable else "#55758f", 15, INK, 2)
                if (x, y) in path and not closed:
                    pg.draw.circle(u.screen, MINT, (a - 39, b - 40), 10)
                    u.pic("check", a - 39, b - 40, 19)
                if t == "_":
                    u.text("+", a, b, 55)
                    pg.draw.circle(u.screen, INK, (a, b), 38, 3)
                    continue
                if t == "s":
                    for xx in (-57, 27):
                        pg.draw.line(u.screen, INK, (a + xx, b), (a + xx + 30, b), 17)
                    pg.draw.line(u.screen, INK, (a - 27, b), (a + 21, b - 31), 12)
                for d in EDGES.get(t, ()):
                    dx, dy = DIR[d]
                    end = (a + 61 * dx, b + 64 * dy)
                    pg.draw.line(u.screen, INK, (a, b), end, 27)
                for d in EDGES.get(t, ()):
                    dx, dy = DIR[d]
                    pg.draw.line(
                        u.screen,
                        GOLD if closed else MILK,
                        (a, b),
                        (a + 61 * dx, b + 64 * dy),
                        14,
                    )
                    pg.draw.circle(u.screen, GOLD if closed else MILK, (a, b), 7)
                if t in "sS":
                    for i in (-27, 27):
                        pg.draw.circle(u.screen, INK, (a + i, b), 12)
                        pg.draw.circle(u.screen, GOLD, (a + i, b), 7)
                if t == "b":
                    pg.draw.circle(u.screen, INK, (a, b - 6), 42)
                    pg.draw.circle(u.screen, GOLD if closed else WHITE, (a, b - 6), 37)
                    pg.draw.lines(
                        u.screen,
                        INK,
                        False,
                        [
                            (a - 8, b + 24),
                            (a - 16, b - 14),
                            (a, b - 2),
                            (a + 16, b - 14),
                            (a + 8, b + 24),
                        ],
                        5,
                    )
                    u.panel(a, b + 28, 44, 21, "#a4c5d8", 7, INK, 0)
                elif movable and t.isdigit():
                    u.pic("undo", a + 35, b - 36, 33)
        if closed:
            pg.draw.polygon(u.screen, "#fff198", [(902, 254), (797, 140), (1003, 140)])
        u.pic("tower" if closed else "dark", 902, 310, 196)
        for i in range(3):
            u.pic(
                "star" if i < self.level % 3 + int(closed) else "coin",
                847 + 55 * i,
                452,
                42 if i < self.level % 3 + int(closed) else 21,
            )
        if closed:
            u.button(
                "next",
                512,
                547,
                398,
                70,
                "Ozdoba zdobyta! Dalej" if self.level == 8 else "Dalej",
                "right",
                MINT,
            )
            u.hint("next")
        else:
            if self.level >= 9:
                u.button(
                    "power",
                    886,
                    547,
                    236,
                    71,
                    "Wyłącz prąd" if self.power else "Włącz test",
                    fill=CORAL if self.power else MINT,
                )
                if self.power or connected:
                    u.hint("power")
                    u.text(
                        "Blokada przewodów" if self.power else "Gotowe do testu",
                        410,
                        550,
                        28,
                        MILK,
                        467,
                        3,
                    )
                    return
            u.text("Sprawdzony odcinek", 513, 551, 24, MILK, 410, 3)
            pg.draw.circle(u.screen, MINT, (372, 550), 15)
            u.pic("check", 372, 550, 25)
            # Hint at the first incorrect editable piece, including a bend
            # that accepts the input but points into empty space.
            expected = {(2, 0): "3", (2, 1): "1", (3, 1): "4", (3, 0): "2"}
            for y, row in enumerate(self.board):
                for x, t in enumerate(row):
                    if t in "_s" or (t.isdigit() and t != expected[x, y]):
                        u.hint(key(x, y))
                        return
