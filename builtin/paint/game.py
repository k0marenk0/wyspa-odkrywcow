import json

import pygame as pg

from core.ui import BLUE, GOLD, INK, MILK, MINT, WHITE, stamp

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
    pointer_keys = ("size-slider",)
    cursor_key = "size-slider"

    def __init__(self, ctx, state):
        self.ctx = ctx
        state = state or {}
        self.pages = state.get("pages", {})
        self.levels = json.loads((ctx.folder / "sheets.json").read_text("utf8"))
        self.current = state.get("current", "-1")
        self.number = state.get("number", 1)
        self.sizes = state.get("sizes", [8, 32])
        if len(self.sizes) != 2 or not all(
            type(v) is int and 2 <= v <= 90 for v in self.sizes
        ):
            raise ValueError("Grubość")
        self.view = "menu"
        self.page = 0
        self.color = 2
        self.tool = 0
        self.stroke = None
        self.cursor = [381, 234]
        self.thumbs = {}

    @property
    def width(self):
        return self.sizes[int(self.tool == 5)]

    def size(self, w):
        self.sizes[int(self.tool == 5)] = max(2, min(90, round(w)))

    def save(self):
        return dict(
            version=2,
            pages=self.pages,
            current=self.current,
            number=self.number,
            sizes=self.sizes,
        )

    def update(self, dt):
        pass

    def tip(self):
        return "paint"

    def prompt(self):
        title = {
            "menu": "Malowanki",
            "list": "Wybierz kolorowankę",
            "art": TOOLS[self.tool],
            "sizes": "Rozmiar • " + TOOLS[self.tool],
            "gallery": "Moje obrazki",
        }
        return title[self.view], "paint" if self.view == "menu" else None, 1

    def open(self, key):
        self.key = key
        self.tool = 0 if key.startswith("-") else 4
        if key.startswith("-"):
            self.current = key
        self.view = "art"
        self.stroke = None
        self.history = self.pages.setdefault(key, [])
        self.thumbs.pop(key, None)
        self.prepare(key)
        self.reset()
        self.ctx.checkpoint()

    def prepare(self, key):
        self.base = pg.Surface(AREA.size)
        self.base.fill(WHITE)
        self.ink = None
        if key.startswith("-"):
            return
        file = key if key.startswith("new") else "page" + key
        self.base.blit(
            pg.image.load(
                str(self.ctx.folder / "assets" / (file + ".png"))
            ).convert_alpha(),
            (0, 0),
        )
        if key.startswith("new"):
            # Niezależna warstwa konturu nie znika pod gumką ani pod pędzlem.
            mask = pg.mask.from_threshold(self.base, pg.Color(INK), (109, 104, 86, 255))
            self.ink = mask.to_surface(setcolor=INK, unsetcolor=(0, 0, 0, 0))
            self.base.fill(WHITE)
            self.base.blit(self.ink, (0, 0))

    def reset(self):
        self.paper = self.base.copy()
        for op in self.history:
            self.apply(self.paper, op)

    def apply(self, s, op):
        tool, color, width, pts = op
        if tool == 6:
            s.blit(self.base, (0, 0))
            return
        col = WHITE if tool == 5 else COLORS[color]
        a, b = pts[0], pts[-1]
        if tool == 4:
            old = s.get_at(a)
            if old == pg.Color(col) or (self.ink is not None and self.ink.get_at(a).a):
                return
            mask = pg.mask.from_threshold(s, old, (2, 2, 2, 255)).connected_component(a)
            mask.to_surface(surface=s, setcolor=col, unsetcolor=None)
        elif tool in (2, 3):
            r = pg.Rect(a, (b[0] - a[0], b[1] - a[1]))
            r.normalize()
            if r.w and r.h:
                (pg.draw.ellipse if tool == 2 else pg.draw.rect)(s, col, r, width)
        else:
            points = [a, b] if tool == 1 else pts
            if len(points) > 1:
                pg.draw.lines(s, col, False, points, width)
            for pt in points:
                pg.draw.circle(s, col, pt, width // 2)
        if self.ink is not None:
            s.blit(self.ink, (0, 0))

    def gesture(self, key, pos, phase):
        self.size(2 + 88 * (pos[0] - 244) / 536)
        if phase == "end":
            self.ctx.checkpoint()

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
        if self.view == "sizes":
            self.size(self.width + dx - dy)
            return True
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
            self.open(self.current)
        elif k == "new":
            if self.pages.get(self.current):
                self.number += 1
                self.current = "-" + str(self.number)
            self.open(self.current)
        elif k in ("list", "gallery", "menu"):
            self.view = k
            self.page = 0
            self.stroke = None
            self.ctx.checkpoint()
        elif k in ("prev", "next"):
            self.page += 1 if k == "next" else -1
        elif k.startswith("page"):
            self.open("new" + k[4:])
        elif k.startswith("saved:"):
            self.open(k[6:])
        elif k.startswith("c:"):
            self.color = int(k[2:])
            if self.tool == 5:
                self.tool = 0
        elif k.startswith("t:"):
            self.stroke = None
            self.tool = int(k[2:])
        elif k == "width":
            self.stroke = None
            self.view = "sizes"
        elif k in ("size-slider", "done"):
            self.view = "art"
            self.ctx.checkpoint()
        elif k.startswith("width:"):
            self.size(int(k[6:]))
            self.view = "art"
            self.ctx.checkpoint()
        elif k in ("smaller", "bigger"):
            self.size(self.width + (1 if k == "bigger" else -1))
        elif k == "undo" and self.history:
            self.history.pop()
            self.reset()
        elif k == "clear" and self.history and self.history[-1][0] != 6:
            self.history.append([6, 0, 0, []])
            self.reset()
        elif k == "canvas":
            self.point(
                (13 + self.cursor[0], 111 + self.cursor[1]),
                "end" if self.stroke else "start",
            )

    def header(self, u):
        u.text(TOOLS[self.tool], 293, 47, 24, INK, 151)
        if self.tool != 4:
            u.button(
                "width",
                462,
                47,
                184,
                65,
                "Rozmiar " + str(self.width),
                fill=MINT,
                size=21,
            )
        else:
            u.text("Dotknij pola", 464, 47, 21, BLUE, 176)
        blank = self.key.startswith("-")
        u.button(
            "new" if blank else "list",
            650,
            47,
            174,
            65,
            "+ Nowa" if blank else "Inny wzór",
            fill=GOLD,
            size=22,
        )

    def thickness(self, u):
        col = "#b4cfe0" if self.tool == 5 else COLORS[self.color]
        u.panel(512, 329, 925, 447)
        u.text("Wybierz kropkę albo przesuń suwak", 512, 143, 27)
        for i, width in enumerate((2, 6, 12, 22, 36, 55, 80)):
            x = 146 + i * 122
            u.button(
                "width:" + str(width),
                x,
                234,
                108,
                102,
                fill=GOLD if width == self.width else WHITE,
            )
            pg.draw.circle(u.screen, INK, (x, 234), width // 2 + 2)
            pg.draw.circle(u.screen, col, (x, 234), width // 2)
        u.button("smaller", 157, 352, 80, 73, "−", size=40)
        u.button("bigger", 866, 352, 80, 73, "+", size=40)
        u.hit("size-slider", 512, 352, 582, 80)
        u.panel(512, 352, 545, 21, WHITE, 11)
        x = 244 + int(536 * (self.width - 2) / 88)
        pg.draw.line(u.screen, BLUE, (244, 352), (x, 352), 11)
        pg.draw.circle(u.screen, INK, (x, 352), 26)
        pg.draw.circle(u.screen, GOLD, (x, 352), 22)
        u.panel(351, 466, 479, 123, WHITE, 18)
        for offset in (2, 0):
            c = INK if offset else col
            pg.draw.line(u.screen, c, (185, 466), (407, 466), self.width + offset * 2)
            for cx in (185, 407):
                pg.draw.circle(u.screen, c, (cx, 466), self.width // 2 + offset)
        u.text(str(self.width), 519, 466, 35)
        u.button("done", 764, 468, 257, 84, "Gotowe", "check", MINT)

    def thumb(self, key):
        if key not in self.thumbs:
            self.prepare(key)
            self.history = self.pages.get(key, [])
            self.reset()
            self.thumbs[key] = pg.transform.smoothscale(self.paper, (212, 130))
        return self.thumbs[key]

    def album(self, u):
        gallery = self.view == "gallery"
        keys = (
            [key for key, ops in reversed(list(self.pages.items())) if ops]
            if gallery
            else ["new" + str(i) for i in range(len(self.levels))]
        )
        total = max(1, (len(keys) + 4) // 5)
        self.page = min(self.page, total - 1)
        u.button("menu", 121, 137, 192, 69, "Wróć", "left")
        u.text(
            ("Moje obrazki" if gallery else "Kolorowanki")
            + f"   •   {self.page + 1} / {total}",
            512,
            135,
            29,
            MILK,
            512,
            3,
        )
        if gallery:
            u.button("new", 894, 137, 206, 70, "+ Nowa", fill=GOLD)
        if not keys:
            u.text("Tu znajdziesz swoje rysunki.", 512, 332, 32, MILK, 814, 3)
        for j, key in enumerate(keys[5 * self.page : 5 * self.page + 5]):
            x, y = (242 + j * 270, 275) if j < 3 else (379 + (j - 3) * 270, 477)
            name = (
                self.levels[int(key[3:])]
                if key.startswith("new")
                else ("Rysunek " + key[1:])
                if key.startswith("-")
                else "Dawna praca " + str(int(key) + 1)
            )
            u.button("saved:" + key if gallery else "page" + key[3:], x, y, 248, 186)
            u.pic(self.thumb(key), x, y - 17, 212, 130)
            u.text(name, x, y + 65, 21, INK, 228)
        if self.page:
            u.button("prev", 60, 371, 81, 91, icon="left", fill=GOLD)
        if self.page < total - 1:
            u.button("next", 963, 371, 81, 91, icon="right", fill=GOLD)

    def draw(self, u):
        u.bg("sea")
        if self.view == "menu":
            for j, (k, title, icon) in enumerate(
                [
                    ("blank", "Rysuj swobodnie", "🎨"),
                    ("list", "20 kolorowanek", "🦋"),
                    ("gallery", "Moje obrazki", "💌"),
                ]
            ):
                x = 189 + j * 323
                u.button(k, x, 305, 298, 303)
                u.pic(stamp(icon), x, 269, 175)
                u.text(title, x, 410, 27, INK, 276)
            u.button("new", 512, 526, 318, 77, "+ Nowa kartka", fill=GOLD, size=27)
        elif self.view in ("list", "gallery"):
            self.album(u)
        elif self.view == "sizes":
            self.thickness(u)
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
