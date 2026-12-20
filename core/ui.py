import math
from functools import lru_cache

import pygame as pg

from .data import ROOT

W, H = 1024, 600
INK = "#193952"
MILK = "#fff7df"
GOLD = "#ffca42"
MINT = "#7be8bd"
CORAL = "#ff9975"
BLUE = "#246b82"
WHITE = "#ffffff"


def stamp(glyph):
    return f"stamps/{ord(glyph):x}"


def rect(x, y, w, h):
    box = pg.Rect(0, 0, w, h)
    box.center = round(x), round(y)
    return box


def viewport(size):
    scale = min(size[0] / W, size[1] / H)
    return rect(size[0] // 2, size[1] // 2, round(W * scale), round(H * scale))


def local(view, pos):
    if not view.collidepoint(pos):
        return None
    return (
        ((pos[0] - view.x) * 2 + 1) * W // (2 * view.w),
        ((pos[1] - view.y) * 2 + 1) * H // (2 * view.h),
    )


@lru_cache(maxsize=64)
def font(size):
    return pg.font.Font(str(ROOT / "assets" / "Nunito.ttf"), size)


@lru_cache(maxsize=160)
def image(name):
    return pg.image.load(str(ROOT / "assets" / (name + ".png"))).convert_alpha()


@lru_cache(maxsize=200)
def scaled(pic, w, h):
    scale = min(w / pic.get_width(), h / pic.get_height())
    return pg.transform.smoothscale(
        pic,
        (
            max(1, round(pic.get_width() * scale)),
            max(1, round(pic.get_height() * scale)),
        ),
    )


@lru_cache(maxsize=300)
def lettering(label, size, col):
    return font(size).render(label, True, col)


class UI:
    def __init__(self, app):
        self.app = app
        self.screen = pg.Surface((W, H))
        self.buttons = {}
        self.cues = []
        self.t = 0
        self.focus = None

    def begin(self):
        self.buttons = {}
        self.cues = []
        self.t = 0 if self.app.option("still") else self.app.time

    def bg(self, name):
        self.screen.blit(image(name), (0, 0))

    def pic(self, name, x, y, w, h=None):
        pic = scaled(
            image(name) if isinstance(name, str) else name, int(w), int(h or w)
        )
        self.screen.blit(pic, pic.get_rect(center=(round(x), round(y))))

    def text(self, label, x, y, size=26, col=INK, width=995, outline=0):
        label = str(label)
        size = min(size, max(9, int(size * width / max(1, font(size).size(label)[0]))))
        pic = lettering(label, size, col)
        box = pic.get_rect(center=(round(x), round(y)))
        if outline:
            stroke = lettering(label, size, INK)
            for i in range(12):
                a = i * math.pi / 6
                self.screen.blit(
                    stroke,
                    box.move(
                        round(math.cos(a) * outline), round(math.sin(a) * outline) + 1
                    ),
                )
        self.screen.blit(pic, box)

    def panel(self, x, y, w, h, fill=MILK, r=22, edge=INK, shadow=4):
        box = rect(x, y, w, h)
        if shadow:
            pg.draw.rect(self.screen, edge, box.move(0, shadow), border_radius=r)
        pg.draw.rect(self.screen, fill, box, border_radius=r)
        if edge:
            pg.draw.rect(self.screen, edge, box, 3, border_radius=r)
        return box

    def hit(self, key, x, y, w, h):
        self.buttons[key] = rect(x, y, w, h)

    def button(self, key, x, y, w=66, h=66, label="", icon=None, fill=MILK, size=24):
        self.hit(key, x, y, w, h)
        self.panel(x, y, w, h, fill, min(23, h // 2))
        if icon:
            a = min(h - 14, 46) if label else min(h - 14, w - 12)
            self.pic(icon, x if not label else x - w / 2 + 12 + a / 2, y, a)
            if label:
                x += a / 2 + 3
                w -= a + 6
        if label:
            self.text(label, x, y, size, width=w - 16)

    def at(self, pos):
        return next(
            (
                k
                for k, b in reversed(list(self.buttons.items()))
                if pos and b.collidepoint(pos)
            ),
            None,
        )

    def focus_move(self, dx, dy):
        if self.focus not in self.buttons:
            self.focus = next(iter(self.buttons), None)
            return
        x, y = self.buttons[self.focus].center

        def score(key):
            a, b = self.buttons[key].center
            forward = (a - x) * dx + (b - y) * dy
            across = abs((a - x) * dy - (b - y) * dx)
            return (
                forward <= 0,
                forward + across * 2 + across**2 / max(1, abs(forward)),
            )

        self.focus = min(
            (k for k in self.buttons if k != self.focus), key=score, default=self.focus
        )

    def ring(self, key, col=GOLD):
        if key in self.buttons:
            box = self.buttons[key].inflate(8, 8)
            pg.draw.rect(self.screen, INK, box.inflate(4, 4), 6, border_radius=24)
            pg.draw.rect(self.screen, col, box, 5, border_radius=22)

    def hint(self, *keys):
        self.cues = [k for k in keys if k in self.buttons]

    def finish(self, show):
        if show and self.cues:
            a = self.buttons[self.cues[0]]
            b = self.buttons[self.cues[-1]]
            v = min(1, max(0, (self.t % 2.6 - 0.6) / 1.35))
            self.ring(self.cues[0], MINT)
            if a != b:
                self.ring(self.cues[-1], MINT)
            x = a.centerx + (b.centerx - a.centerx) * v
            y = a.centery + (b.centery - a.centery) * v
            self.pic(
                "hand",
                min(990, x + 24),
                min(566, y + 29 + 6 * math.sin(5 * self.t)),
                65,
            )
        if self.focus in self.buttons:
            self.ring(self.focus)
            box = self.buttons[self.focus]
            self.pic("star", box.left + 6, box.top + 6, 34)
