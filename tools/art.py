"""Generate original illustrations. Run from the project directory with cairosvg + pillow."""

import io
import math
import random
from pathlib import Path

import cairosvg
from PIL import Image, ImageChops

random.seed(14)
ink = "243e52"
brown = "643831"
cream = "fff4d1"
red = "f35b46"
gold = "ffbe35"
sea = "149da2"


def attr(f, s=None, k=3):
    return (
        ' fill="'
        + ("none" if not f else "#" + f if len(f) == 6 else "url(#" + f + ")")
        + '"'
        + (f' stroke="#{s}" stroke-width="{k}"' if s else "")
    )


def p(d, f=None, s=None, k=3):
    return f'<path d="{d}"{attr(f, s, k)}/>'


def e(x, y, a, b, f, s=None, k=3):
    return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}"{attr(f, s, k)}/>'


def c(x, y, a, f, s=None, k=3):
    return e(x, y, a, a, f, s, k)


def r(x, y, w, h, t, f, s=None, k=3):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{t}"{attr(f, s, k)}/>'


def g(x, y, z, b, a=0):
    return f'<g transform="translate({x} {y}) rotate({a}) scale({z})">{b}</g>'


def grad(n, a, b):
    return f'<linearGradient id="{n}" x2="0" y2="100%"><stop stop-color="#{a}"/><stop offset="1" stop-color="#{b}"/></linearGradient>'


defs = "".join(
    grad(*x.split())
    for x in [
        "water 7be4dc 1eadc3",
        "deep 218ea9 115770",
        "sky ffe5a9 77d9e7",
        "grass c1e958 5aba67",
        "night 182b56 755692",
        "wood f7bd6d ca7344",
        "fur c67c43 92452c",
        "sun fff5a9 ffaa26",
        "cloth ff8053 e43d3c",
        "blue 50d3d8 18769b",
        "green 95d757 1b996a",
    ]
)


def save(name, w, h, b, z=2, grain=False):
    data = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" stroke-linecap="round" stroke-linejoin="round"><defs>{defs}</defs>{b}</svg>'
    im = (
        Image.open(
            io.BytesIO(cairosvg.svg2png(bytestring=data.encode(), scale=z * 1.5))
        )
        .convert("RGBA")
        .resize((w * z, h * z), Image.Resampling.LANCZOS)
    )
    if grain:
        field = Image.effect_noise(im.size, 4)
        im = ImageChops.add(
            im.convert("RGB"), Image.merge("RGB", (field,) * 3), offset=-128
        )
    im.save("assets/" + name + ".png")
    return im


def eye(x, y):
    return e(x, y, 6, 8, "362331") + c(x - 1, y - 3, 2.4, "ffffff")


def face():
    return (
        eye(51, 68)
        + eye(109, 68)
        + e(40, 81, 10, 5, "ed8862")
        + e(120, 81, 10, 5, "ed8862")
    )


otter = "".join(
    c(x, 39, 16, "a85c36", brown, 4) + c(x, 39, 9, "703d32") for x in (23, 137)
)
otter += p("M13 68 Q21 12 78 14 Q142 11 149 73 C161 145 -5 144 13 68Z", "fur", brown, 4)
otter += p(
    "M26 80 C24 50 51 39 80 61 C112 38 138 52 136 82 C132 128 29 128 26 80", "ffdda2"
)
otter += (
    face()
    + e(80, 81, 23, 14, "fff2c7")
    + p("M72 74 Q80 70 88 74 Q88 81 80 82 Q72 80 72 74", "39212b", brown)
    + p("M80 82 Q75 92 69 85 M80 82 Q85 92 91 85", None, brown, 2.5)
)
otter += p("M34 84 l-23 -4 M34 89 l-20 5 M126 84 l23 -4 M126 89 l20 5", None, brown, 2)
otter += g(
    80,
    19,
    1,
    p("M-42 9 Q-39 -11 -17 -11 L19 -11 Q42 -9 43 7 Q0 16 -42 9", "fff8dd", ink, 3)
    + r(-37, 5, 74, 11, 4, "286987", ink)
    + p("M0 -7v10 M-6 -2 Q0 6 6 -2", None, gold, 2.6),
    -10,
)
save("otter", 160, 140, otter)
fox = (
    p(
        "M18 60 L16 10 Q37 10 54 37 Q80 30 106 37 Q122 12 144 10 L142 60 L154 87 Q80 163 6 87Z",
        "e97032",
        brown,
        4,
    )
    + p("M9 85 Q45 72 80 95 Q115 72 151 85 Q82 159 9 85", "ffebc1")
    + face()
    + e(80, 95, 9, 6, ink)
)
owl = (
    p(
        "M16 20L47 36 Q80 26 113 36 L144 20 Q134 44 143 66 C156 151 4 151 17 66 Q26 46 16 20",
        "956455",
        brown,
        4,
    )
    + "".join(c(x, 68, 31, cream) + c(x, 68, 17, gold) + eye(x, 68) for x in [49, 111])
    + p("M70 87L80 102 90 87Z", gold, brown)
)
cat = (
    p(
        "M15 66 L19 12 L54 37 Q80 31 106 37 L141 12 L145 66 C167 149 -7 149 15 66",
        "b6cbcc",
        ink,
        4,
    )
    + face()
    + p("M73 87h14l-7 6Z", "e66967", ink)
    + p(
        "M80 93 q-6 10 -14 3 M80 93 q6 10 14 3 M29 88 l-24 -5 M131 88 l24 -5 M72 36l8 13 8 -13",
        None,
        ink,
        3,
    )
)
for name, b in [("sowa", owl), ("lisek", fox), ("kotek", cat)]:
    save(name, 160, 140, b)
letter = (
    r(6, 18, 88, 64, 7, cream, ink, 4)
    + p("M9 78L50 44 91 78 M9 22L50 58 91 22", None, "c08051", 4)
    + c(50, 56, 10, red, brown)
)
apple = (
    p("M50 28 C-8 3 6 90 38 91 Q50 87 62 91 C95 90 109 1 50 28Z", "cloth", "99392c", 4)
    + p("M50 31 Q54 19 43 8", None, brown, 6)
    + p("M52 22 Q60 0 81 9 Q73 26 52 22", "72ba40", "397442")
    + e(29, 43, 5, 9, "ffb586")
)
pear = (
    p(
        "M50 15 C72 15 57 33 80 54 C119 111 -18 109 20 54 C38 34 31 16 50 15",
        "grass",
        "49723b",
        4,
    )
    + p("M48 20Q49 9 59 5", None, brown, 5)
    + e(35, 51, 5, 11, "f5ff9b")
)
box = (
    r(9, 24, 82, 66, 8, "wood", brown, 4)
    + r(6, 19, 88, 21, 6, "ffcd72", brown, 4)
    + r(41, 19, 18, 71, 2, "ef5443", brown)
    + p("M50 20C9 21 24 -13 50 20C77 -12 90 21 50 20", red, brown)
)
star = p(
    "M50 6L65 32 94 38 74 61 78 92 50 78 22 92 26 61 6 38 36 32Z", "sun", "984e28", 4
) + p("M31 46L42 44 50 28", None, "fffbea", 5)
weight = (
    c(50, 24, 16, None, ink, 9)
    + p("M28 34H72L91 87H9Z", "456281", ink, 5)
    + p("M31 42l-12 37", None, "94c3de", 5)
)
coin = (
    c(50, 50, 44, "sun", "9d531a", 4)
    + c(50, 50, 35, None, "ed9121", 4)
    + p("M19 30Q27 16 44 15", None, "fffce5", 5)
)
basket = (
    p("M20 54 C18 -6 82 -6 80 54", None, brown, 8)
    + p("M8 43H92L79 89H21Z", "wood", brown, 4)
    + p("M21 61H79 M26 76H74 M34 48L40 86 M66 48L60 86", None, "995031", 4)
    + r(4, 38, 92, 14, 5, "ffcd72", brown, 4)
)
for name in "letter apple pear box star weight coin basket".split():
    save(name, 100, 100, globals()[name])


def flag(col=red):
    return (
        p("M2 80V2", None, brown, 5)
        + p("M3 4Q22 -1 52 15 Q24 17 3 30Z", col, brown, 3)
        + c(2, 2, 4, gold, brown, 2)
    )


boat = (
    p("M100 23V155", None, brown, 7)
    + p("M93 34Q45 57 20 127L93 115Z", "fff8d8", ink, 4)
    + p("M108 38Q163 73 173 121L108 110Z", "cloth", ink, 4)
    + p("M109 65Q138 79 168 111L109 88", "fff4d6")
    + g(98, 8, 0.95, flag())
    + p("M9 134Q92 151 192 127 L165 166Q112 192 35 169Z", "wood", ink, 5)
    + p("M24 153Q100 175 178 148L165 166Q112 192 35 168Z", "blue", ink, 3)
    + p("M8 132Q92 152 192 126", None, ink, 11)
    + p("M8 132Q92 152 192 126", None, "ffd680", 5)
    + c(104, 151, 18, cream, ink, 3)
    + c(104, 151, 8, ink)
    + p("M104 137v5 M104 161v5 M90 151h5 M114 151h5", None, red, 6)
)
save("boat", 200, 190, boat)
tower = (
    p("M49 193L65 72H135L151 193Q100 207 49 193", "fff2ce", ink, 4)
    + p("M61 96Q100 105 139 96L144 131Q100 141 56 131Z", "cloth", ink, 2)
    + p("M53 158Q100 168 147 158L151 192Q100 207 49 192Z", "cloth", ink, 2)
    + r(72, 34, 56, 47, 5, "sun", ink, 5)
    + p("M86 37V74M114 37V74 M100 12V6", None, ink, 4)
    + p("M61 36Q100 -10 139 36Z", "cloth", ink, 4)
    + c(100, 7, 5, gold, ink)
    + r(54, 73, 92, 12, 4, "37738a", ink)
    + r(48, 190, 104, 11, 4, "37738a", ink)
    + p("M84 196V167A16 16 0 0 1 116 167V196Z", "347597", ink, 4)
    + c(100, 119, 10, "5fc5da", ink, 4)
    + c(108, 178, 3, gold)
    + p("M53 49l-14 -7 M52 60l-18 4 M147 49l14 -7 M148 60l18 4", None, "fff6ab", 6)
)
save("tower", 200, 210, tower)
save(
    "dark",
    200,
    210,
    tower.replace("url(#sun)", "#47607f").replace("#fff6ab", "#4e5980"),
)
shop = (
    g(53, 5, 0.9, flag())
    + g(183, 5, 0.9, flag())
    + r(33, 50, 174, 113, 6, "a76039", brown, 4)
    + r(43, 58, 154, 83, 4, "723f34")
    + r(26, 136, 188, 51, 6, "wood", brown, 4)
    + p("M34 154H206 M34 171H206", None, "b56336", 3)
)
for i in range(8):
    shop += g(25 + i * 23, 101, 0.33, [apple, pear][i % 2])
    shop += g(13 + i * 25, 112, 0.34, [pear, apple][i % 2])
shop += r(17, 136, 206, 14, 5, "ffce77", brown, 4) + r(
    50, 28, 140, 30, 4, "fff5ca", brown, 4
)
for i in range(7):
    x = 50 + i * 20
    a = 8 + i * 32
    shop += p(
        f"M{x} 31h20L{a + 32} 78q-16 30 -32 0Z", ["cloth", "fff5cc"][i % 2], brown, 2.7
    )
shop += g(95, 4, 0.5, apple) + g(92, 132, 0.56, basket)
save("shop", 240, 200, shop)


def tree(x, y, z):
    return g(
        x,
        y,
        z,
        p("M0 0V-64", None, "855037", 10)
        + p(
            "M0 -12L-34 -12L-20 -33 L-28 -33 L-13 -54 L-20 -54 L0 -90 L20 -54 L13 -54 L28 -33 L20 -33 L34 -12Z",
            "green",
            "237866",
            3,
        )
        + p("M-9 -52L0 -66 6 -57M-15 -28L-7 -39", None, "b7e95d", 4),
    )


save("tree", 80, 100, tree(40, 95, 1))


def island(x, y, z):
    b = (
        e(0, 13, 203, 70, "8af4db")
        + e(0, 8, 192, 65, "fffce3")
        + e(0, 6, 188, 62, "efae5c")
        + e(0, 1, 187, 59, "ffe392")
        + e(-5, -12, 172, 54, "grass", "65994c", 2)
    )
    for i in range(26):
        a = random.uniform(-3, 0)
        b += e(
            151 * math.cos(a),
            40 * math.sin(a) - 19,
            24,
            random.randint(13, 28),
            "grass",
        )
    for i in range(54):
        a = random.random() * math.tau
        xx = 159 * math.cos(a)
        yy = 51 * math.sin(a) - 11
        b += e(
            xx,
            yy,
            random.randint(2, 6),
            2,
            random.choice(["fff3a2", "78ae48", "faf7d1"]),
        )
    for xx, yy, zz in [
        (-115, -22, 1.3),
        (-150, -5, 0.9),
        (-96, -12, 0.75),
        (110, -17, 1.5),
        (144, -12, 0.97),
        (99, -6, 0.76),
    ]:
        b += tree(xx, yy, zz)
    b += e(0, 0, 100, 19, "82ad4b")
    return g(x, y, z, b)


def waves(top=0):
    b = ""
    for i in range(240):
        x = random.randrange(1024)
        y = random.randrange(top, 600)
        b += g(
            x,
            y,
            random.uniform(0.32, 1.4),
            p(
                "M-12 0q6 4 12 0q6 4 12 0",
                None,
                random.choice(["b9fff0", "70edd7", "32b3c2"]),
                2.3,
            ),
        )
    return b


def cloud(x, y, z):
    return g(
        x,
        y,
        z,
        e(0, 0, 67, 13, "fffcee")
        + c(-25, -8, 21, "fffcee")
        + c(5, -16, 26, "fffcee")
        + c(29, -7, 16, "fffcee"),
    )


water = r(0, 0, 1024, 600, 0, "water") + waves()
sky = (
    r(0, 0, 1024, 176, 0, "sky")
    + cloud(136, 101, 1.5)
    + cloud(675, 95, 0.9)
    + cloud(972, 108, 1.2)
    + cloud(365, 116, 0.64)
)
sky += p(
    "M0 166 Q80 42 150 151 Q205 101 260 155 Q320 94 431 160 Q482 130 552 165 Q603 89 690 150 Q780 120 840 153 Q946 63 1024 154V171H0",
    "64bec2",
) + r(0, 164, 1024, 6, 2, "cfffea")
for x, y in [(406, 137), (605, 124), (577, 135), (295, 92)]:
    sky += g(x, y, 0.8, p("M-10 -4Q-4 -5 0 1 Q4 -6 10 -6", None, "417884", 3))
dock = ""
for i in range(8):
    dock += r(12 + i * 25, 30, 25, 72, 5, "wood", "84462d")
for x in [16, 180]:
    dock += (
        r(x, 18, 19, 98, 7, "ab623c", brown)
        + e(x + 9, 21, 10, 5, "ffda88", brown)
        + p(f"M{x - 1} 36h21M{x - 1} 43h21", None, cream, 4)
    )
dock += g(32, -9, 0.82, flag()) + g(89, 9, 0.72, box)
save("dock", 220, 123, dock)
b = (
    water
    + sky
    + island(216, 299, 1.04)
    + island(818, 260, 0.96)
    + island(1060, 464, 0.97)
    + island(-75, 525, 0.85)
)
b += p("M294 337 C360 422 400 289 493 367 S684 402 795 271", None, None).replace(
    "/>", ' stroke="#fffacc" stroke-width="6" stroke-dasharray="6 15"/>'
)
for x, y, z in [
    (403, 220, 0.25),
    (596, 210, 0.17),
    (697, 509, 0.33),
    (317, 437, 0.26),
    (951, 339, 0.17),
    (64, 394, 0.23),
]:
    b += g(
        x,
        y,
        z,
        e(0, 0, 72, 23, "adfff2")
        + e(0, 0, 60, 17, "74c88d")
        + tree(0, 0, 1.25)
        + tree(-29, 0, 0.7),
    )
# Flowering banks and distant hot-air balloons
for x, y, z in [(346, 145, 0.7), (643, 131, 0.48), (600, 117, 0.34)]:
    b += g(
        x,
        y,
        z,
        p("M-12 16L-6 34H6L12 16", None, brown, 3)
        + r(-7, 32, 14, 10, 2, "wood", brown, 2)
        + e(0, 0, 23, 26, "cloth", ink, 3)
        + e(0, 0, 10, 26, cream)
        + c(-12, -10, 5, "ffffff"),
    )
for x, y in [(67, 252), (345, 269), (705, 219), (950, 208), (954, 432), (25, 495)]:
    for i in range(4):
        a = x + i * 9
        d = y + 7 * math.sin(i * 3)
        b += (
            e(a, d + 6, 10, 5, "green")
            + c(a, d, 6, cream if i % 2 else "ff8891")
            + c(a, d, 3, gold)
        )
save("map", 1024, 600, b, 1, True)
save("sea", 1024, 600, water + sky, 1, True)
save(
    "day",
    1024,
    600,
    water
    + sky
    + island(980, 275, 1.23)
    + island(44, 280, 1.28)
    + g(807, 165, 0.88, shop)
    + g(22, 169, 0.91, shop)
    + r(0, 375, 1024, 225, 0, "wood")
    + "".join(p(f"M0 {y}h1024", None, "b76e43", 4) for y in range(380, 600, 53)),
    1,
    True,
)
night = (
    r(0, 0, 1024, 600, 0, "night")
    + "".join(
        c(
            random.randint(0, 1024),
            random.randint(0, 440),
            random.choice([1, 1, 2]),
            cream,
        )
        for i in range(160)
    )
    + c(898, 202, 48, "ffe8ac")
    + p(
        "M0 445 Q88 247 249 435 Q415 188 632 440 Q801 320 917 442 Q960 390 1024 369 V466H0",
        "314672",
    )
    + r(0, 440, 1024, 160, 0, "deep")
    + waves(445)
)
save("night", 1024, 600, night, 1, True)
save(
    "river",
    1024,
    600,
    r(0, 0, 1024, 600, 0, "grass")
    + "".join(
        tree(random.randint(0, 1024), random.randint(0, 600), 0.75) for _ in range(170)
    ),
    1,
    True,
)
icons = {
    "home": p("M7 31L32 9 57 31 M15 26V54H26V37H38V54H49V26", None, ink, 6),
    "pause": r(15, 10, 12, 44, 5, ink) + r(37, 10, 12, 44, 5, ink),
    "sound": p("M7 24H16L30 12V52L16 40H7Z", ink, ink)
    + p("M40 23Q49 32 40 41 M48 14Q65 32 48 50", None, ink, 5),
    "lock": r(19, 8, 26, 38, 14, None, ink, 6)
    + r(9, 25, 46, 32, 8, ink)
    + c(32, 38, 5, gold)
    + r(30, 40, 4, 9, 2, gold),
    "close": p("M16 16L48 48M48 16L16 48", None, ink, 8),
    "grid": "".join(r(x, y, 20, 20, 5, ink) for x in (9, 35) for y in (9, 35)),
    "play": p("M17 10L53 32 17 54Z", ink, ink, 5),
    "undo": p("M10 28L27 12 M10 28L27 44 M11 28H40Q57 28 51 48", None, ink, 7),
    "check": p("M10 32L26 48 54 14", None, ink, 8),
    "hand": p(
        "M19 37V11C19 2 30 2 30 11V27Q35 20 40 27Q47 23 50 31Q56 28 57 37L52 55L29 59L8 38Q6 28 19 37Z",
        "fff7dc",
        ink,
        4,
    ),
}
for a, name in enumerate(["right", "down", "left", "up"]):
    icons[name] = g(32, 32, 1, p("M-18 0H19 M3 -17L20 0L3 17", None, ink, 8), a * 90)
for name, b in icons.items():
    save(name, 64, 64, b)
save("icon", 180, 180, c(90, 90, 86, "blue", ink, 5) + g(9, 20, 1, otter))
for folder, name in [
    ("builtin/targ", "shop"),
    ("builtin/poczta", "boat"),
    ("builtin/latarnia", "tower"),
    ("template", "star"),
]:
    Path(folder + "/assets/cover.png").write_bytes(
        Path("assets/" + name + ".png").read_bytes()
    )

# Treasure cove, sunset and three collectible enamel badges.
defs += (
    grad("dusk", "3d397f", "ffad86")
    + grad("bay", "459eb4", "124265")
    + grad("pearl", "ffffff", "a892fa")
)
harbor = (
    r(0, 0, 1024, 300, 0, "dusk") + c(856, 53, 31, "fff3bc") + c(843, 41, 27, "534487")
)
for _ in range(70):
    harbor += c(
        random.randint(0, 1024), random.randint(6, 230), random.choice([1, 2]), cream
    )
harbor += p(
    "M0 173Q83 138 201 238Q270 161 362 250Q480 190 553 252Q780 143 861 229Q962 142 1024 192V290H0",
    "514481",
)
for x in range(-5, 1040, 31):
    y = random.randrange(222, 256)
    harbor += r(x, y, 31, 66, 2, "343666") + p(f"M{x - 5} {y}l20 -19 20 19Z", "923c60")
    for dx in (5, 18):
        harbor += r(x + dx, y + 5, 7, 10, 2, "ffda77")
harbor += r(0, 276, 1024, 324, 0, "bay")
for _ in range(390):
    x = random.randrange(1024)
    y = random.randrange(278, 600)
    harbor += r(
        x,
        y,
        random.randrange(5, 42),
        random.randrange(1, 4),
        2,
        random.choice(
            ["5bb3bc", "96d3c7", "ffcf88"] if y < 326 else ["4195ad", "286d93"]
        ),
    )
for side in (0, 1024):
    sign = 1 if side == 0 else -1
    for i in range(7):
        harbor += r(
            side + sign * i * 47 - 24, 508 - i * 6, 48, 150, 6, "wood", brown, 3
        )
    for i in (0, 6):
        x = side + sign * (i * 47 + 12)
        harbor += r(x - 18, 465, 36, 128, 9, "wood", brown) + e(
            x, 466, 18, 8, cream, brown
        )
for start in (0, 706):
    harbor += p(f"M{start} 1q159 143 318 0", None, ink, 3)
    for i in range(1, 10):
        x = start + i * 31.8
        y = 286 * (i / 10) * (1 - i / 10)
        harbor += r(x - 5, y, 10, 9, 2, ink) + c(x, y + 12, 7, cream if i % 2 else gold)
save("harbour", 1024, 600, harbor, 1, True)
medal = c(70, 70, 66, "sun", brown, 4) + c(70, 70, 56, "deep", cream, 3)
shine = p("M106 12l5 14 14 5-14 5-5 14-5-14-14-5 14-5Z", cream)
crown = (
    p("M29 48L52 67L70 32L89 67L112 48L99 97H40Z", "sun", brown, 4)
    + r(38, 89, 64, 14, 5, gold, brown)
    + p("M70 60l9 12-9 12-9-12Z", "cloth", brown, 2)
)
for x, y in [(29, 48), (70, 32), (112, 48)]:
    crown += c(x, y, 6, cream, brown, 2)
shell = (
    "".join(
        g(70, 97, 1, e(0, -29, 15, 40, "cloth", brown, 2), angle)
        for angle in range(-66, 67, 22)
    )
    + c(70, 74, 25, "pearl", ink, 3)
    + c(62, 64, 8, "ffffff")
    + e(70, 99, 36, 9, "ff9581", brown)
)
horse = (
    p(
        "M85 24L72 33Q45 30 48 52L29 58L34 71L57 65Q48 85 74 94Q89 104 73 107Q62 108 66 98Q43 102 56 116Q74 130 94 109Q101 95 83 76L104 61L89 56L100 44L85 42Z",
        "sun",
        brown,
        4,
    )
    + c(61, 49, 6, ink)
    + c(60, 47, 2, cream)
    + p("M61 75l10 4M66 84l10 4", None, brown)
)
for key, shape in zip(("latarnia", "targ", "poczta"), (crown, shell, horse)):
    save(key + "-prize", 140, 140, medal + shape + shine)
