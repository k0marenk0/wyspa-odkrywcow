"""Painted toy parts. Angles are in radians, positive clockwise on screen."""

import math
from functools import lru_cache

import pygame as pg

from core.ui import rect

from .model import radius

D = "#243852"
B = "#76432d"
ORANGE = "#ef9845"
Y = "#ffcd52"
C = "#fff1bc"
R = "#ed6351"
T = "#22afa0"
S = "#6196b5"
W = "#fffdf3"
V = pg.Vector2
pi = math.pi


def polar(r, a):
    return V(math.cos(a), math.sin(a)) * r


def circ(s, p, r, c, edge=D, k=3):
    pg.draw.circle(s, c, p, r)
    if edge:
        pg.draw.circle(s, edge, p, r, k)


def seg(s, p, q, w=10, c=ORANGE, edge=D, k=3):
    for color, b in ((edge, w + 2 * k), (c, w)):
        if color:
            d = V(q) - p
            if d.length_squared():
                z = d.normalize().rotate(90) * (b / 2)
                pg.draw.polygon(s, color, [p + z, q + z, q - z, p - z])
            for a in (p, q):
                pg.draw.circle(s, color, a, b / 2)


def slab(s, x, y, w, h, col=ORANGE, edge=D, r=7):
    q = rect(x, y, w, h)
    pg.draw.rect(s, col, q, border_radius=r)
    if edge:
        pg.draw.rect(s, edge, q, width=3, border_radius=r)


def board(s, a, b, w=21):
    a, b = V(a), V(b)
    seg(s, a, b, w, "#bd6438", B)
    seg(s, a - V(0, 3), b - V(0, 3), w - 5, "#f8af56", None)
    seg(s, a - V(0, 6), b - V(0, 6), 2, "#ffdc8c", None)
    for pt in (a, b):
        circ(s, pt, 4, C, B, 2)


def gear(s, p, r, a=0, col=Y):
    p = V(p)
    count = round(r / 4)
    tooth = []
    for i in range(count):
        for d, dr in ((-0.4, -5), (-0.19, 5), (0.19, 5), (0.4, -5)):
            tooth.append(p + polar(r + dr, a + (i + d) * math.tau / count))
    pg.draw.polygon(s, col, tooth)
    pg.draw.lines(s, D, True, tooth, 3)
    circ(s, p, r * 0.68, D, None)
    circ(s, p, r * 0.63, "#b56b35" if col == Y else "#22677c", None)
    for j in range(6):
        seg(s, p, p + polar(r * 0.62, a + j * pi / 3), r * 0.17, col, None)
    circ(s, p, r * 0.29, C, D, 2)
    circ(s, p, r * 0.14, D, None)
    circ(s, p + polar(r * 0.82, a), 4, W, None)


def wheel(s, p, r, a=0):
    p = V(p)
    circ(s, p, r, "#40546a")
    circ(s, p, r * 0.8, T, D, 2)
    circ(s, p, r * 0.65, "#d4f4e3", D, 2)
    for j in range(6):
        seg(s, p, p + polar(r * 0.64, a + j * pi / 3), max(3, r * 0.14), T, None)
    circ(s, p, r * 0.28, Y, D, 2)
    circ(s, p, r * 0.11, B, None)


def rotor(s, p, r, a):
    p = V(p)
    for i in range(4):
        arm = polar(r, a + i * pi / 2)
        tip = p + arm
        seg(s, p, tip, 5, C, D, 2)
        seg(s, p + arm * 0.53, tip, r * 0.23, R if i % 2 else W, D, 2)
    circ(s, p, r * 0.23, Y)


def rope(s, a, b):
    seg(s, V(a), V(b), 5, "#ffce77", B, 2)


def item(s, k, p, a=0):
    x, y = p
    p = V(p)
    if k in ("short", "long", "beam", "base", "bar", "ramp"):
        d = polar(26 if k == "short" else 45, a)
        board(s, p - d, p + d)
    elif k == "frame":
        for dx in (-29, 29):
            board(s, (x + dx, y - 32), (x + dx, y + 32), 17)
        board(s, (x - 37, y - 34), (x + 37, y - 34), 15)
    elif k in ("axle", "shaft"):
        seg(s, (x - 37, y), (x + 37, y), 19, S)
        for dx in (-30, 30):
            slab(s, x + dx, y, 16, 43, Y)
    elif k in ("handle", "arm"):
        q = p + polar(66 if k == "arm" else 42, a)
        seg(s, p, q, 13, Y)
        circ(s, p, 12, S)
        circ(s, q, 14, R)
        circ(s, q - V(4, 4), 5, "#ffba87", None)
    elif k == "pivot":
        pts = [(x, y - 33), (x - 40, y + 31), (x + 40, y + 31)]
        pg.draw.polygon(s, T, pts)
        pg.draw.lines(s, D, True, pts, 4)
        circ(s, p + V(0, 10), 10, C)
    elif k in ("tire", "wheel", "pulley", "double"):
        wheel(s, p, 46 if k == "tire" else 32, a)
        if k in ("pulley", "double"):
            seg(s, p, p + V(0, 38 if k == "double" else -38), 10, Y)
            circ(s, p, 8, R)
    elif k in ("pinion", "cog"):
        gear(s, p, radius(k), a, Y if k == "cog" else T)
    elif k == "link":
        rope(s, (x, y - 50), (x, y - 19))
        item(s, "hook", (x, y + 11))
    elif k in ("cord", "rope", "wire"):
        col = R if k == "wire" else Y
        for i in (-10, 0, 10):
            circ(s, (x + i, y), 30, col, D, 3)
        circ(s, p, 17, W, B)
        seg(s, (x + 7, y + 24), (x + 39, y + 36), 7, col, D, 2)
    elif k == "hook":
        pg.draw.arc(s, D, rect(x, y + 11, 48, 48), pi * 0.93, 2 * pi + 0.38, 16)
        pg.draw.arc(s, Y, rect(x, y + 11, 42, 42), pi * 0.93, 2 * pi + 0.38, 10)
        seg(s, (x + 16, y + 11), (x, y - 22), 10, Y, D, 2)
        circ(s, (x, y - 25), 12, R)
        circ(s, (x, y - 25), 5, D, None)
    elif k == "bucket":
        pg.draw.arc(s, D, rect(x, y - 4, 56, 60), 0, pi, 5)
        slab(s, x, y + 11, 70, 50, T)
        for h in (-12, 24):
            slab(s, x, y + h, 78, 10, C, r=4)
    elif k == "box":
        slab(s, x, y, 72, 65, "#bf6037", B)
        for dx in (-22, 0, 22):
            slab(s, x + dx, y, 22, 56, ORANGE, B, 2)
        board(s, (x - 24, y - 21), (x + 24, y + 21), 14)
        for h in (-27, 27):
            slab(s, x, y + h, 80, 13, Y, B, 3)
    elif k == "barrel":
        circ(s, p, 36, ORANGE, B)
        circ(s, p, 29, Y, B)
        for i in range(3):
            q = polar(25, a + i * pi / 3)
            pg.draw.line(s, B, p + q, p - q, 3)
        circ(s, p + polar(16, a + 0.6), 6, B, None)
    elif k == "ball":
        circ(s, p, 30, R)
        circ(s, p + polar(14, a), 9, C, None)
    elif k in ("bear", "big"):
        z = 37 if k == "big" else 27
        for dx in (-0.77, 0.77):
            circ(s, (x + dx * z, y - 0.77 * z), z * 0.46, ORANGE, B)
        circ(s, p, z, ORANGE, B)
        circ(s, (x, y + z * 0.37), z * 0.47, C, None)
        circ(s, (x, y + z * 0.21), z * 0.17, B, None)
        for dx in (-0.4, 0.4):
            circ(s, (x + dx * z, y - z * 0.15), 4, D, None)
    elif k in ("rock", "weight"):
        pts = [
            (x - 40, y + 20),
            (x - 24, y - 18),
            (x + 13, y - 36),
            (x + 38, y - 10),
            (x + 44, y + 27),
            (x - 28, y + 30),
        ]
        pg.draw.polygon(s, "#657a93", pts)
        pg.draw.polygon(s, "#aac6db", pts[:4])
        pg.draw.lines(s, D, True, pts, 4)
    elif k == "gate":
        slab(s, x, y, 104, 28, W)
        for dx in (-36, -8, 20):
            pg.draw.line(s, R, (x + dx, y + 10), (x + dx + 13, y - 10), 11)
    elif k == "mast":
        board(s, (x, y - 38), (x, y + 38))
        board(s, (x - 42, y - 33), (x + 42, y - 33))
    elif k in ("wind", "fan"):
        slab(s, x, y + 22, 16, 61, S)
        rotor(s, p - V(0, 12), 41, a)
    elif k == "water":
        wheel(s, p, 38, a)
        for j in range(8):
            circ(s, p + polar(40, a + j * pi / 4), 8, Y, D, 2)
    elif k == "sun":
        slab(s, x, y + 32, 23, 39, S)
        slab(s, x, y - 4, 105, 72, "#3169a4")
        for dx in (-30, -10, 10, 30):
            pg.draw.line(s, "#c0f1fc", (x + dx, y - 36), (x + dx, y + 28), 2)
        for dy in (-15, 7):
            pg.draw.line(s, "#c0f1fc", (x - 48, y + dy), (x + 48, y + dy), 2)
    elif k == "battery":
        slab(s, x, y - 36, 24, 17, Y)
        slab(s, x, y, 52, 68, T)
        slab(s, x, y - 24, 52, 23, R)
        for dy in (-21, 17):
            pg.draw.line(s, W, (x - 9, y + dy), (x + 9, y + dy), 4)
        pg.draw.line(s, W, (x, y - 29), (x, y - 13), 4)
    elif k == "lamp":
        circ(s, (x, y - 10), 33, Y if a else "#daeff1")
        if a:
            for i in range(9):
                seg(
                    s,
                    V(x, y - 10) + polar(41, i * 0.7),
                    V(x, y - 10) + polar(52, i * 0.7),
                    5,
                    Y,
                    None,
                )
        slab(s, x, y + 24, 36, 24, S)
        circ(s, (x - 10, y - 20), 8, W, None)
    elif k == "motor":
        seg(s, (x, y), (x + 46, y), 14, S)
        slab(s, x, y, 69, 55, T)
        circ(s, (x - 17, y), 27, Y)
        circ(s, V(x - 17, y) + polar(12, a), 7, B, None)
    elif k == "magnet":
        pg.draw.arc(s, D, rect(x, y, 74, 78), pi, 2 * pi, 25)
        pg.draw.arc(s, R, rect(x, y, 68, 72), pi, 2 * pi, 19)
        for dx in (-25, 25):
            slab(s, x + dx, y - 14, 24, 37, W)
    elif k == "spring":
        for h in range(-20, 25, 11):
            seg(s, (x - 30, y + h), (x + 30, y + h - 5), 7, Y)
    elif k == "switch":
        slab(s, x, y, 63, 38, R)
        slab(s, x, y + 22, 96, 23, S)
    elif k == "lever":
        item(s, "pivot", (x, y + 8))
        item(s, "beam", (x, y - 26), -0.25)
    elif k == "cart":
        item(s, "base", p)
        for dx in (-26, 26):
            wheel(s, (x + dx, y + 18), 18)


@lru_cache(maxsize=60)
def icon(k):
    s = pg.Surface((150, 144), pg.SRCALPHA)
    item(
        s,
        k,
        (49 if k in ("arm", "handle") else 75, 72),
        -0.38 if k in ("long", "short", "beam", "handle", "arm") else 0,
    )
    bounds = s.get_bounding_rect()
    return s.subsurface(bounds).copy()


@lru_cache(maxsize=4)
def back(style):
    s = pg.Surface((700, 350))
    night = style == "night"
    for y in range(350):
        col = pg.Color("#1a3b65" if night else "#a5e5f4").lerp(
            "#7761a6" if night else "#fff6cc", y / 350
        )
        pg.draw.line(s, col, (0, y), (699, y))
    if not night:
        for size, col in [(49, "#fff6b8"), (40, "#ffe38b"), (32, "#ffcf65")]:
            circ(s, (520, 62), size, col, None)
        for x, y in [(175, 70), (207, 45), (193, 88)]:
            pg.draw.arc(s, "#468da6", rect(x - 6, y, 15, 12), 0.1, pi - 0.16, 2)
            pg.draw.arc(s, "#468da6", rect(x + 6, y, 15, 12), 0.1, pi - 0.16, 2)
    if night:
        circ(s, (609, 62), 34, C, None)
        circ(s, (596, 51), 31, "#304574", None)
        for i in range(36):
            circ(s, (i * 157 % 697, i * 89 % 201), i % 3 + 1, W, None)
    else:
        for x, y in [(91, 62), (638, 85), (316, 39)]:
            for dx, dy, z in [(-32, 0, 22), (0, -13, 31), (28, 0, 19)]:
                circ(s, (x + dx, y + dy), z, "#fffbea", None)
            slab(s, x, y + 10, 118, 20, "#fffbea", None, 10)
    for i in range(9):
        circ(
            s, (i * 95, 305 + i % 3 * 21), 108, "#435984" if night else "#75c7bf", None
        )
        circ(
            s,
            (i * 104 - 30, 352 - i % 3 * 12),
            92,
            "#274470" if night else "#32aaa7",
            None,
        )
    sea = style in ("sea", "night")
    slab(s, 350, 343, 712, 100, "#2996b4" if sea else "#c88a50", None, 0)
    slab(s, 350, 293, 712, 17, "#9af0eb" if sea else "#92d466", None, 0)
    for i in range(38):
        x = i * 113 % 699
        y = 307 + i * 13 % 43
        seg(s, (x, y), (x + 14, y), 3, "#6dcbd5" if sea else "#e9ab64", None)
    if sea:
        # Far away in the bay, boats sail past the construction site.
        for x, y, d in ((56, 312, 29), (639, 314, 37)):
            pole = "#4d8595" if not night else "#263f66"
            seg(s, (x, y - d), (x, y), 3, pole, None)
            pg.draw.polygon(
                s, "#fff6da", [(x + 3, y - d + 2), (x + 3, y - 6), (x + d * 0.7, y - 6)]
            )
            pg.draw.polygon(
                s, "#fa9072", [(x - 3, y - d + 8), (x - 3, y - 6), (x - 16, y - 6)]
            )
            pg.draw.polygon(
                s,
                pole,
                [(x - 22, y - 2), (x + 27, y - 2), (x + 18, y + 6), (x - 14, y + 6)],
            )
            seg(s, (x - 24, y + 9), (x + 26, y + 9), 2, "#9fefed", None)
    else:
        for x, y, h in ((53, 264, 103), (92, 266, 72), (633, 265, 87), (667, 259, 102)):
            seg(s, (x, y), (x, y + 18), 9, "#78694b", None)
            for j, c in enumerate(["#167c78", "#219289", "#44b699"]):
                dy = y - j * h / 4
                w = h * (0.36 - 0.04 * j)
                pg.draw.polygon(s, c, [(x - w, dy), (x + w, dy), (x, dy - h * 0.56)])
        for i in range(10):
            x = 24 + i * 71
            for d in (-4, 4):
                circ(s, (x + d, 288), 4, W, None)
            circ(s, (x, 285), 4, Y, None)
    return s


def ramp(s, m, n, t):
    two = n >= 4
    h = (152, 152, 152, 205, 96, 96)[n]
    end = V(565, 282 - h * (2 if two else 1))
    slab(s, 630, (end.y + 300) / 2, 126, 300 - end.y, "#b0673c", B)
    for x in (587, 665):
        board(s, (x, end.y), (x, 298))
    board(s, end, (687, end.y))
    # Deck, pennant and a landing for the cargo.
    seg(s, (675, 26), (675, end.y), 6, B)
    pg.draw.polygon(s, R, [(672, 23), (626, 34), (672, 45)])
    board(s, (14, 282), (115, 282), 18)
    segments = []
    for k in ["slope2", "slope"] if two else ["slope"]:
        length = (260 if two else 488) if m.get(k) != "short" else (155 if two else 185)
        start = end + V(-math.sqrt(max(0, length**2 - h**2)), min(h, length))
        if k in m:
            board(s, start, end, 19)
        segments.insert(0, (start, end))
        end = start
    if "cargo" in m:
        u = (1 - t if n in (1, 4) else t) * len(segments)
        i = min(int(u), len(segments) - 1)
        p, q = segments[i]
        pos = p.lerp(q, u - i) - V(0, 47)
        item(s, m["cargo"], pos, t * 13)
        if n == 0:
            circ(s, pos, 14, C, B, 2)
            circ(s, pos + V(0, 2), 8, R, None)
            circ(s, pos + V(3, -7), 4, T, None)
        if n == 5:
            slab(s, pos.x, pos.y + 4, 29, 18, "#ffe6c8", B, 4)
            slab(s, pos.x, pos.y - 5, 33, 8, "#ff98a0", B, 3)
            circ(s, pos - V(0, 12), 5, R, None)


def lever(s, m, placed, n, t):
    j = placed.get("support", ("", 1))[1]
    piv = V(270 + 80 * j, 205)
    if "support" in m:
        item(s, "pivot", (piv.x, 245))
        board(s, (piv.x - 62, 282), (piv.x + 62, 282))
    delta = (3 + j - 1) - (2 if n in (1, 3, 4, 5) else 1) * (3 - j + 1)
    angle = (0.12 if delta < 0 else -0.18 if n not in (2, 3) or delta > 0 else 0) * t

    def point(x):
        return piv + polar(x - piv.x, angle)

    if "beam" in m:
        board(s, point(69), point(632), 24)
        circ(s, piv, 10, Y)
    if n not in (2, 3):
        x, y = point(110)
        seg(s, (x, y - 80), (x, y - 44), 16, R)
        pg.draw.polygon(s, R, [(x - 24, y - 48), (x + 24, y - 48), (x, y - 21)])
    for k, x in (("left", 110), ("right", 590)):
        if k in m:
            item(s, m[k], point(x) - V(0, 40 if m[k] == "bear" else 51))


def winding(s, m, n, t):
    if "frame" in m:
        for x in (223, 449):
            board(s, (x, 85), (x, 303), 30)
        board(s, (202, 70), (470, 70), 20)
    slab(s, 333, 318, 302, 63, "#966047", B)
    slab(s, 333, 291, 326, 23, "#f7b976", B)
    for x in range(217, 475, 60):
        slab(s, x, 329, 56, 31, "#c78150", B, 5)
    for x in range(190, 455, 60):
        slab(s, x + 25, 305, 56, 22, "#d69d64", B, 5)
    slab(s, 333, 290, 282, 10, "#6ee5ef", B, 5)
    if n in (4, 7):
        for i in range(3):
            x = 82 + 52 * i
            y = 245 - (i % 2) * 37
            seg(s, (x, y), (x, 286), 7, "#428151", None)
            for j in range(8):
                circ(s, V(x, y) + polar(16, j * pi / 4), 9, Y, None)
            circ(s, (x, y), 13, B, None)
    if "shaft" in m:
        seg(s, (200, 104), (500, 104), 19, S)
        slab(s, 335, 104, 148, 52, ORANGE, B)
        for x in (261, 407):
            slab(s, x, 104, 15, 70, Y)
    if "handle" in m:
        item(s, m["handle"], (500, 104), t * math.tau * 2)
    y = (
        259 - 87 * t
        if n not in (3, 4, 7)
        else 171 + 91 * t
        if n == 3
        else 171 + 91 * (1 - abs(2 * t - 1))
    )
    if "cord" in m:
        for i in range(4 + int((264 - y) / 10)):
            rope(s, (286 + 8 * i, 82), (290 + 8 * i, 127))
        rope(s, (350, 127), (350, y - 26))
    if "cargo" in m:
        item(s, m["cargo"], (350, y))
        if n == 6:
            slab(s, 350, y + 34, 75, 35, ORANGE, B)
        elif n in (4, 7) and t > 0.5:
            slab(s, 350, y, 58, 8, "#65e2fa", None)


def car(s, m, placed, n, t, ok):
    bumpy = n in (2, 5)
    tunnel = n in (3, 6)
    if bumpy:
        for x in (432, 548):
            circ(s, (x, 290), 21, B)
            circ(s, (x, 289), 12, ORANGE, None)
    if tunnel:
        slab(s, 596, 68, 209, 84, "#6c7293")
        # A low lintel clears the box on small wheels only.
        for j in range(4):
            slab(s, 520 + j * 51, 74, 47, 45, "#999ec2", "#4c587e", 8)
        slab(s, 596, 121, 209, 45, Y)
        for dx in range(505, 678, 42):
            seg(s, (dx, 133), (dx + 17, 109), 10, D, None)
    r1, r2 = [46 if m.get(k) == "tire" else 32 for k in ("rear", "front")]
    offset = t * 167
    if bumpy and ok:
        offset = t * 179
    x = 330 + offset
    y = 282 - max(r1, r2) - 21 - (17 * math.sin(pi * t * 3) ** 2 if bumpy else 0)
    if "base" in m:
        board(s, (x - 178, y), (x + 178, y), 26)
    if "axle" in m:
        seg(s, (x - 128, y + 21), (x + 128, y + 21), 13, S)
    for k, dx, r in (("rear", -127, r1), ("front", 127, r2)):
        if k in m:
            wheel(s, (x + dx, y + 21), r, offset / r)
    if "cargo" in m:
        j = placed.get("cargo", ("", 1))[1]
        item(s, "box", (x + (j - 1) * (150 + t * 55), y - 48))
    if not ok and t > 0:
        seg(s, (x + 182, 164), (x + 182, 210), 9, R)


def crane(s, m, n, t):
    if "mast" in m:
        board(s, (275, 304), (275, 64), 38)
        board(s, (275, 202), (414, 64), 18)
        board(s, (86, 62), (591, 62), 25)
        board(s, (199, 303), (354, 303), 20)
    if "weight" in m:
        rope(s, (119, 67), (119, 97))
        item(s, "weight", (119, 112))
    double = m.get("lower") == "double"
    y = 250 - 89 * t
    if "cord" in m:
        rope(s, (423, 77), (423, 113 + (178 if double else 89) * t))
        rope(s, (423, 77), (467, 77))
        rope(s, (467, 77), (467, y if double else y + 4))
        if double:
            rope(s, (535, 77), (535, y))
            wheel(s, (501, y), 34, -t * 3)
            rope(s, (501, y), (501, y + 27))
    if "block" in m:
        wheel(s, (445, 80), 23, -t * (6 if double else 3))
    if "hook" in m:
        x = 501 if double else 467
        item(s, "hook", (x, y + 19 if double else y - 9))
        slab(s, x, y + 60 if double else y + 36, 96, 38, ORANGE, B)
    if "cord" in m:
        circ(s, (423, 113 + t * (178 if double else 89)), 13, R)


def gears(s, m, count, t):
    radii = [radius(m.get("g" + str(i), "cog")) for i in range(count)]
    start = 350 - sum(radii)
    for i, r in enumerate(radii):
        x = start + r
        if "g" + str(i) in m:
            gear(
                s,
                (x, 185),
                r,
                (-1) ** i * t * math.tau * radii[0] / r + (i % 2) * pi / (r // 4),
                Y if i % 2 else T,
            )
            y = 185 - r - 25
            direction = 1 if i % 2 == 0 else -1
            seg(s, (x - 24 * direction, y), (x + 25 * direction, y), 6, R, W, 2)
            for dy in (-9, 9):
                seg(
                    s, (x + 13 * direction, y + dy), (x + 25 * direction, y), 6, R, W, 2
                )
        start += r * 2
    seg(s, (98, 270), (602, 270), 13, S)
    for x in (128, 572):
        circ(s, (x, 270), 5, C)


def energy(s, m, device, t, n):
    if n in (0, 7):
        for i in range(3):
            x = 76 + i * 26
            y = 75 + i * 17
            seg(s, (x - 41, y), (x + 36, y), 5, "#5ba9c9", W, 2)
            for dy in (-6, 6):
                seg(s, (x + 25, y + dy), (x + 36, y), 5, "#5ba9c9", None)
    if n in (1, 6):
        for j in range(3):
            seg(s, (27, 208 + 9 * j), (255, 208 + 9 * j), 8, "#5ebacc", None)
            for i in range(6):
                x = 42 + i * 34 + 8 * (j % 2)
                seg(s, (x, 208 + 9 * j), (x + 17, 208 + 9 * j), 2, W, None)
    if n in (2, 4):
        for j in range(3):
            seg(s, (255 + j * 34, 44), (167 + j * 21, 113), 6, Y, W, 2)
    if "source" in m:
        item(s, m["source"], (141, 183), t * 9)
    if "wire" in m:
        for y, col in ((191, R), (219, D)):
            seg(s, (181, y), (504, y), 8, col)
            if t:
                circ(s, (190 + 300 * ((4 * t) % 1), y), 8, Y)
    if "consumer" in m:
        item(s, m["consumer"], (541, 209), t * 14)
    if device == "fan":
        rotor(s, (541, 116), 49, t * 15)
    elif device == "bridge":
        seg(s, (463, 120), (463, 185), 14, B)
        board(s, (463, 120), V(463, 120) + polar(183, -t * 0.54), 18)
        circ(s, (463, 120), 12, Y)
        x = 248 + 332 * t
        slab(s, x, 303, 116, 24, R)
        slab(s, x, 280, 62, 34, W)
        for dx in (-15, 14):
            circ(s, (x + dx, 280), 8, T)
    elif device == "car":
        board(s, (302, 144), (655, 144), 14)
        item(s, "cart", (391 + 170 * t, 99), 0)
    elif device == "boat":
        x = 338 + 215 * t
        slab(s, x, 302, 139, 25, R)
        seg(s, (x, 241), (x, 299), 6, B)
        pg.draw.polygon(s, W, [(x + 6, 242), (x + 6, 282), (x + 47, 282)])


def scene(plan, placed, t=0, ok=True):
    c, n = plan.c, plan.n
    m = plan.merged(placed)
    style = (
        "night" if c == 6 and n in (3, 5, 7) else "sea" if c in (0, 4, 6) else "land"
    )
    s = back(style).copy()
    if not ok and c == 6:
        t = 0
    elif not ok and c != 5:
        t = 0.15 * math.sin(pi * t)
    if c == 0:
        ramp(s, m, n, t)
    if c == 1:
        lever(s, m, placed, n, t)
    if c == 2:
        winding(s, m, n, t)
    if c == 3:
        car(s, m, placed, n, t, ok)
    if c == 4:
        crane(s, m, n, t)
    if c == 5:
        gears(s, m, plan.gears, t)
    if c == 6:
        energy(s, m, plan.device, t, n)
    return s
