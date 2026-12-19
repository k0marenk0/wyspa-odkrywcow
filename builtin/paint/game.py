import json

import pygame as pg

from core.ui import GOLD, INK, WHITE

COLORS = [
    INK,
    WHITE,
    "#f05248",
    "#ff994b",
    "#ffd43b",
    "#88d73b",
    "#00aa80",
    "#44dce8",
    "#3987e9",
    "#7449be",
    "#ff78a6",
    "#955539",
]
TOOLS = ["Pędzel", "Linia", "Koło", "Ramka", "Wypełnij", "Gumka"]
AREA = pg.Rect(13, 111, 762, 468)


class Game:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.levels = json.loads((ctx.folder / "levels.json").read_text())
        self.pages = (state or {}).get("pages", {})
        self.view = "menu"
        self.page = 0
        self.color = 2
        self.tool = 0
        self.width = 6
        self.stroke = None
        self.cursor = [381, 234]

    def save(self):
        return {"pages": self.pages}

    def tip(self):
        return "paint"

    def update(self, dt):
        pass

    def prompt(self):
        return (
            {
                "menu": "Malowanki",
                "list": "Wybierz kolorowankę",
                "art": TOOLS[self.tool],
            }[self.view],
            "paint" if self.view == "menu" else None,
            1,
        )

    def open(self, n):
        self.n = n
        self.tool = 4 if n >= 0 else 0
        self.view = "art"
        self.stroke = None
        self.history = self.pages.setdefault(str(n), [])
        self.reset()

    def reset(self):
        self.paper = pg.Surface(AREA.size)
        self.paper.fill(WHITE)
        if self.n >= 0:
            self.paper.blit(self.load(self.n), (0, 0))
        for op in self.history:
            self.apply(self.paper, op)

    def load(self, n):
        return pg.image.load(
            str(self.ctx.folder / "assets" / f"page{n}.png")
        ).convert_alpha()

    def apply(self, s, op):
        tool, color, width, pts = op
        col = WHITE if tool == 5 else COLORS[color]
        a, b = pts[0], pts[-1]
        if tool == 6:
            s.fill(WHITE)
            if self.n >= 0:
                s.blit(self.load(self.n), (0, 0))
        elif tool == 4:
            old = s.get_at(a)
            if old == pg.Color(INK) or old == pg.Color(col):
                return
            mask = pg.mask.from_threshold(s, old, (2, 2, 2, 255)).connected_component(a)
            mask.to_surface(surface=s, setcolor=col, unsetcolor=None)
        elif tool in (2, 3):
            rect = pg.Rect(a, (b[0] - a[0], b[1] - a[1]))
            rect.normalize()
            if rect.w and rect.h:
                (pg.draw.ellipse if tool == 2 else pg.draw.rect)(s, col, rect, width)
        else:
            if len(pts) > 1:
                pg.draw.lines(s, col, False, [a, b] if tool == 1 else pts, width)
            for pt in [a, b] if tool == 1 else pts:
                pg.draw.circle(s, col, pt, width // 2)

    def point(self, pos, phase):
        x, y = AREA.topleft
        p = (max(0, min(761, pos[0] - x)), max(0, min(467, pos[1] - y)))
        if phase == "start":
            self.stroke = [self.tool, self.color, self.width, [p]]
        elif self.stroke:
            if self.tool != 4 and self.stroke[-1][-1] != p:
                self.stroke[-1].append(p)
            if phase == "end":
                self.apply(self.paper, self.stroke)
                self.history.append(self.stroke)
                self.stroke = None

    def direction(self, dx, dy):
        if self.view != "art":
            return False
        self.cursor = [
            min(761, max(0, self.cursor[0] + dx * 10)),
            min(467, max(0, self.cursor[1] + dy * 10)),
        ]
        if self.stroke:
            self.point((13 + self.cursor[0], 111 + self.cursor[1]), "move")
        return True

    def action(self, k):
        if k == "blank":
            self.open(-1)
        elif k == "list":
            self.view = "list"
        elif k == "menu":
            self.view = "menu"
            self.stroke = None
            self.ctx.checkpoint()
        elif k == "prev":
            self.page -= 1
        elif k == "next":
            self.page += 1
        elif k.startswith("page"):
            self.open(int(k[4:]))
        elif k.startswith("c:"):
            self.color = int(k[2:])
        elif k.startswith("t:"):
            self.tool = int(k[2:])
        elif k == "width":
            self.width = {6: 14, 14: 26, 26: 2, 2: 6}[self.width]
        elif k == "undo" and self.history:
            self.history.pop()
            self.reset()
        elif k == "clear":
            self.history.append([6, 0, 0, []])
            self.reset()
        elif k == "canvas":
            self.point(
                (13 + self.cursor[0], 111 + self.cursor[1]),
                "end" if self.stroke else "start",
            )

    def draw(self, u):
        u.bg("sea")
        if self.view == "menu":
            for i, (k, title, icon) in enumerate(
                [
                    ("blank", "Rysuj swobodnie", "card-flower"),
                    ("list", "Kolorowanki", "card-rocket"),
                ]
            ):
                x = 278 + i * 468
                u.button(k, x, 334, 414, 346)
                u.pic(icon, x, 288, 190)
                u.text(title, x, 451, 32)
        elif self.view == "list":
            u.button("menu", 121, 134, 188, 68, "Wróć", "left")
            u.text(self.levels[self.page * 9], 512, 133, 35, WHITE, 486, 3)
            for j in range(9):
                i = j + self.page * 9
                x = 512 + (j % 3 - 1) * 214
                y = 241 + j // 3 * 139
                u.button("page" + str(i), x, y, 202, 130)
                if not hasattr(self, "thumbs"):
                    self.thumbs = {}
                if i not in self.thumbs:
                    self.thumbs[i] = pg.transform.smoothscale(self.load(i), (184, 113))
                u.pic(self.thumbs[i], x, y, 184, 113)
            if self.page:
                u.button("prev", 91, 365, 90, 90, icon="left")
            if self.page < 3:
                u.button("next", 933, 365, 90, 90, icon="right")
        else:
            u.panel(394, 345, 774, 480, WHITE, 8)
            u.hit("canvas", 394, 345, 762, 468)
            image = self.paper
            if self.stroke and self.tool != 4:
                image = image.copy()
                self.apply(image, self.stroke)
            u.screen.blit(image, AREA)
            if u.focus == "canvas":
                pg.draw.circle(
                    u.screen, INK, (13 + self.cursor[0], 111 + self.cursor[1]), 9, 2
                )
            for i, c in enumerate(COLORS):
                x = 824 + 78 * (i % 3)
                y = 132 + 66 * (i // 3)
                u.hit("c:" + str(i), x, y, 64, 64)
                pg.draw.circle(u.screen, INK, (x, y), 30)
                pg.draw.circle(u.screen, c, (x, y), 27)
                if self.color == i:
                    pg.draw.circle(u.screen, WHITE if i != 1 else INK, (x, y), 17, 4)
            for i, title in enumerate(TOOLS):
                u.button(
                    "t:" + str(i),
                    824 + 78 * (i % 3),
                    400 + 70 * (i // 3),
                    74,
                    64,
                    title,
                    fill=GOLD if i == self.tool else WHITE,
                    size=20,
                )
            u.button("menu", 824, 544, 72, 68, icon="grid")
            u.button("undo", 902, 544, 72, 68, icon="undo")
            u.button("clear", 980, 544, 72, 68, icon="close")
