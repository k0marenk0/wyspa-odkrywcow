"""Mapa główna. Wyspy pochodzą z metadanych gier, bez ładowania ich kodu."""

import math
from functools import lru_cache

import pygame as pg

from .ui import CORAL, GOLD, MILK, MINT, font, image

# Środek podpisu oraz wysokość ilustracji. Rzędy falują razem, zostawiając
# przestrzeń na podpis i dotyk nawet przy najwyższej wyspie.
SLOTS = (
    (132, 250, 151),
    (379, 241, 150),
    (628, 251, 159),
    (880, 242, 149),
    (144, 451, 156),
    (394, 441, 155),
    (644, 454, 157),
    (892, 441, 154),
)
CREAM = "#fff8de"
NAVY = "#123c5a"


@lru_cache(maxsize=12)
def sprite(sheet, n):
    """Jedna klatka atlasu, z pominięciem przezroczystego marginesu."""
    atlas = image("map/" + sheet)
    cols = 4 if sheet == "islands" else 2
    w, h = atlas.get_size()
    frame = atlas.subsurface(
        n % cols * w // cols, n // cols * h // 2, w // cols, h // 2
    )
    return frame.subsurface(frame.get_bounding_rect(28))


@lru_cache(maxsize=48)
def plaque(w, h, color):
    # Zaokrąglona tabliczka z jasną krawędzią i cieniem pod spodem.
    surface = pg.Surface((w * 3, (h + 5) * 3), pg.SRCALPHA)

    def layer(inset, offset, c):
        r = pg.Rect(
            inset * 3, (inset + offset) * 3, (w - inset * 2) * 3, (h - inset * 2) * 3
        )
        pg.draw.rect(surface, c, r, border_radius=r.h // 2)

    layer(0, 5, (0, 70, 107, 86))
    layer(0, 3, NAVY)
    layer(0, 0, NAVY)
    layer(
        2, 0, {MINT: "#32ba9d", GOLD: "#ee8b25", CORAL: "#f0634b"}.get(color, "#eab76b")
    )
    layer(3, -1, "#fffeef")
    layer(4, 0, color)
    return pg.transform.smoothscale(surface, (w, h + 5))


def plate(u, x, y, w, h, color=CREAM):
    u.screen.blit(plaque(w, h, color), (x - w // 2, y - h // 2))


def control(u, key, x, y, w, label, icon, fill=CREAM):
    u.hit(key, x, y, w, 64)
    plate(u, x, y, w, 64, fill)
    if label:
        u.pic(icon, x - w // 2 + 34, y, 37)
        u.text(label, x + 20, y, 22, NAVY, w - 66)
    else:
        u.pic(icon, x, y, 40)


@lru_cache(maxsize=1)
def lagoon():
    sea = pg.transform.smoothscale(image("map/lagoon"), (1024, 600)).convert()
    # Krótkie morskie szlaki leżą pod lądem. Nie przecinają nazw gier.
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 7), (7, 6), (6, 5), (5, 4), (4, 0)):
        x0, y0, _ = SLOTS[i]
        x1, y1, _ = SLOTS[j]
        for k in range(1, 19):
            t = k / 19
            bend = math.sin(t * math.pi)
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t - 51
            if j == 7 and i == 3:
                x += 85 * bend
            elif j == 0:
                x -= 85 * bend
            else:
                y += (19 if i % 2 else -16) * bend
            p = round(x), round(y)
            pg.draw.aacircle(sea, "#fffde2", p, 3)
    return sea


def glints(u):
    for i, (x, y) in enumerate(
        (
            (45, 138),
            (264, 112),
            (497, 197),
            (751, 124),
            (981, 235),
            (106, 312),
            (267, 373),
            (501, 308),
            (756, 396),
            (984, 301),
            (331, 491),
            (689, 510),
            (558, 480),
            (800, 488),
        )
    ):
        light = math.cos(1.7 * u.t + 2.3 * i)
        if light < 0:
            continue
        r = 2 + round(light * 3)
        pg.draw.polygon(
            u.screen,
            "#f7ffff",
            [
                (x, y - r - 2),
                (x + 1, y - 1),
                (x + r, y),
                (x + 1, y + 1),
                (x, y + r + 2),
                (x - 1, y + 1),
                (x - r, y),
                (x - 1, y - 1),
            ],
        )


def header(a, u):
    if a.testing:
        u.text("Test rodzica", 372, 43, 35, CORAL, 288, 4)
        control(u, "@end-trial", 629, 44, 206, "Zakończ test", "close", CORAL)
    else:
        u.pic(sprite("harbour", 2), 266, 42, 65)
        u.text("Wyspa Odkrywców", 523, 44, 47, NAVY, 450, 5)
        u.text("Wyspa Odkrywców", 523, 40, 47, "#fff9d6", 450, 4)
    control(u, "@list", 111, 44, 196, "Wszystkie gry", "grid")
    control(u, "@volume", 813, 44, 64, "", "sound", MINT)
    control(u, "@lock", 894, 44, 64, "", "lock")
    control(u, "@close", 975, 44, 64, "", "close", CORAL)


def island(a, u, info):
    n = info["map_slot"] - 1
    x, y, h = SLOTS[n]
    key = "@start:" + info["id"]
    label = info["title"]
    w = max(142, min(232, font(23).size(label)[0] + 32))
    top, bottom = y - h - 9, y + 25
    u.hit(key, x, (top + bottom) // 2, 236, bottom - top)
    raised = (
        u.focus == key
        or (a.press and a.press[1] == key)
        or (
            not u.focus
            and not a.press
            and a.hover
            and u.buttons[key].collidepoint(a.hover)
        )
    )
    u.pic(
        sprite("islands", n), x, y - h // 2 - 6 - (3 if raised and u.t else 0), 204, h
    )
    plate(u, x, y, w, 44, GOLD if raised else CREAM)
    u.text(label, x, y, 23, NAVY, w - 20)
    if info["id"] in a.store.decor:
        u.pic("star", x + 72, y - 116, 48)


def footer(a, u):
    last = a.store.profile.get("last")
    can_tell = a.sound.ok and a.sound.level("voice")
    y = 548
    if can_tell:
        playing = a.sound.speaking("story")
        u.hit("@story", 177, 538, 303, 118)
        plate(u, 211, y, 228, 64, CORAL if playing else CREAM)
        u.pic("close" if playing else "sound", 158, y, 36)
        u.text("Zatrzymaj" if playing else "Bajka Tosi", 243, y, 24, NAVY, 138)
    else:
        u.text("Cześć! Tu Tosia.", 223, y, 24, MILK, 185, 3)
    u.pic(sprite("harbour", 0), 87, 537 + 2 * math.sin(1.7 * u.t), 113)
    if last in a.catalog:
        u.hit("@start:" + last + "#last", 512, y, 286, 74)
        plate(u, 512, y, 286, 74, MINT)
        u.pic("play", 411, y, 47)
        u.text("Graj dalej", 534, y - 12, 26, NAVY, 200)
        u.text(a.catalog[last]["title"], 534, y + 14, 18, NAVY, 197)
    else:
        u.pic(sprite("harbour", 3), 402, 535 + 3 * math.sin(1.7 * u.t), 78)
        u.text("Wybierz wyspę!", 548, 546, 27, MILK, 224, 3)
    u.hit("@port", 849, 538, 304, 118)
    plate(u, 801, y, 205, 64, GOLD)
    u.text("Mój port", 788, y, 27, NAVY, 147)
    u.pic(sprite("harbour", 1), 927, 534, 128, 108)


def draw(a, u):
    u.screen.blit(lagoon(), (0, 0))
    glints(u)
    # Wyspy pierwsze w kolejności klawisza Tab. Pola pozostają nieruchome.
    islands = [
        m
        for m in a.catalog.values()
        if m["builtin"]
        and type(m.get("map_slot")) is int
        and 1 <= m["map_slot"] <= len(SLOTS)
    ]
    for info in sorted(islands, key=lambda m: m["map_slot"]):
        island(a, u, info)
    header(a, u)
    footer(a, u)
    notice = a.notice or a.store.warning
    if notice:
        plate(u, 512, 492, 327, 28, GOLD)
        u.text(notice, 512, 492, 18, NAVY, 308)
