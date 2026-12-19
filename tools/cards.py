"""Generate English picture cards and printable line scenes with CairoSVG."""

import json
import math
from pathlib import Path

import cairosvg

ink = "#203658"


def shape(tag, fill, **args):
    return (
        "<"
        + tag
        + " "
        + " ".join(f'{k}="{v}"' for k, v in args.items())
        + f' fill="#{fill}"/>'
    )


def circle(x, y, r, f):
    return shape("circle", f, cx=x, cy=y, r=r)


def box(x, y, w, h, f):
    return shape("rect", f, x=x, y=y, width=w, height=h, rx=5)


def path(d, f):
    return shape("path", f, d=d)


def group(s, x, y, z):
    return f'<g transform="translate({x} {y}) scale({z})">{s}</g>'


def render(file, s, w=120, h=120, lines=False):
    import re

    if lines:
        s = re.sub('fill="#......"', 'fill="white"', s)
    data = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" stroke="{ink}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">{s}</svg>'
    cairosvg.svg2png(
        bytestring=data.encode(), write_to=str(file), scale=1 if lines else 2
    )


r = "ff665a"
y = "ffcd48"
b = "49bce8"
g = "59ce92"
w = "ffffff"
p = "b78cfa"
d = "233557"
eye = circle(46, 45, 4, d) + circle(74, 45, 4, d)
star = path("M60 6L76 40L114 46L86 74L93 111L60 93L27 111L34 74L6 46L44 40Z", y)
icons = dict(
    star=star,
    ball=circle(60, 60, 51, r)
    + path("M12 43 Q60 72 102 31 Q113 43 111 65 Q60 94 12 70Z", y),
    book=box(19, 13, 82, 94, b)
    + box(19, 90, 82, 17, w)
    + box(28, 16, 8, 72, y)
    + group(star, 45, 28, 0.37),
    bag=circle(60, 27, 17, y)
    + box(21, 27, 78, 82, r)
    + box(29, 66, 62, 34, y)
    + box(45, 34, 30, 15, w),
    cup=circle(88, 57, 23, y)
    + circle(88, 57, 12, w)
    + path("M12 26H88L80 96Q50 112 20 96Z", b)
    + group(star, 28, 37, 0.37),
    gift=box(15, 35, 90, 74, r)
    + circle(45, 23, 14, y)
    + circle(75, 23, 14, y)
    + box(10, 32, 100, 23, g)
    + box(51, 32, 18, 77, y),
    tree=box(51, 86, 18, 28, "ce8445")
    + path("M60 6L96 52H82L112 94H8L38 52H24Z", g)
    + circle(59, 42, 7, r)
    + circle(39, 77, 7, y)
    + circle(78, 74, 7, r),
    fish=path("M41 57L7 28V92L41 69Z", r)
    + path("M29 61 Q72 -7 115 59 Q75 120 29 61Z", y)
    + circle(89, 52, 6, d)
    + path("M62 54L41 45L50 71Z", r),
    bird=path("M84 33L114 45L84 54Z", y)
    + circle(65, 57, 36, b)
    + circle(79, 43, 5, d)
    + path("M70 53Q25 51 9 94Q75 96 70 53Z", g),
    dog=circle(60, 58, 43, "ffc078")
    + path("M36 17Q0 24 11 67Q35 72 36 17Z", "a85b47")
    + path("M84 17Q120 24 109 67Q85 72 84 17Z", "a85b47")
    + eye
    + circle(60, 72, 19, w)
    + circle(60, 65, 8, d),
    look=path("M4 60Q60 -9 116 60Q60 129 4 60Z", w)
    + circle(60, 60, 27, b)
    + circle(60, 60, 13, d)
    + circle(53, 53, 6, w),
    find=path("M65 72L75 63L111 98L100 110Z", r)
    + circle(47, 45, 36, y)
    + circle(47, 45, 27, b)
    + circle(38, 36, 7, w),
    listen=path("M34 65C-2 0 111 -14 89 51C78 66 78 110 52 107Q33 108 34 85Z", "ffc694")
    + '<path d="M43 48Q50 21 70 37T55 72M100 14Q120 40 104 66" fill="none"/>',
    jump=circle(60, 19, 14, y)
    + box(48, 35, 24, 36, r)
    + '<path d="M48 44L20 21M72 44L100 21M51 71L41 88L18 76M69 71L79 88L102 76M35 112H85" fill="none" stroke-width="8"/>',
    snow="".join(
        f'<path transform="rotate({a} 60 60)" d="M60 60V9M43 24L60 41L77 24" fill="none" stroke="#429bd6" stroke-width="7"/>'
        for a in range(0, 360, 60)
    ),
    house=box(17, 49, 86, 62, y)
    + path("M5 53L60 9L115 53Z", r)
    + box(30, 62, 23, 24, b)
    + box(65, 68, 25, 43, g),
    flower=box(55, 60, 10, 53, g)
    + "".join(
        circle(
            60 + 29 * math.cos(i * math.pi / 3),
            49 + 29 * math.sin(i * math.pi / 3),
            17,
            r,
        )
        for i in range(6)
    )
    + circle(60, 49, 21, y),
    boat=path("M10 78H110L92 106H27Z", r)
    + path("M54 9V71H9Z", b)
    + path("M62 20V71H101Z", y),
    sun=circle(60, 60, 37, y)
    + eye
    + path("M40 68Q60 93 80 68Z", r)
    + "".join(
        circle(
            60 + 50 * math.cos(i * math.pi / 6),
            60 + 50 * math.sin(i * math.pi / 6),
            5,
            y,
        )
        for i in range(12)
    ),
    cat=path("M17 7L42 25H78L103 7V73Q60 126 17 73Z", y)
    + eye
    + path("M50 61H70L60 71Z", r),
    rocket=path("M41 67L14 105L60 87L106 105L79 67Z", r)
    + path("M39 85Q25 41 60 5Q95 41 81 85Z", b)
    + circle(60, 49, 14, y)
    + path("M46 86L60 115L74 86Z", y),
)
for name, s in icons.items():
    render("assets/card-" + name + ".png", s)
themes = {
    "Przyroda": ["tree", "flower", "sun"],
    "Zwierzęta": ["dog", "cat", "bird"],
    "Przygoda": ["boat", "fish", "rocket"],
    "Zabawki": ["gift", "ball", "house"],
}

levels = []
for theme, names in themes.items():
    for name in names:
        for variant in range(3):
            i = len(levels)
            levels.append(theme)
            s = box(2, 2, 758, 464, w)
            if name in ("boat", "fish"):
                for row in range(3):
                    s += path(
                        f"M0 {290 + row * 56}" + "q38 -32 76 0t76 0" * 5 + "V468H0Z", b
                    )
            else:
                s += path("M0 316 Q185 220 380 323T762 287V468H0Z", g)
            s += group(icons[["sun", "star", "bird"][variant]], 35, 22, 1)
            s += group(icons[["bird", "rocket", "sun"][variant]], 590, 20, 1.1)
            s += group(icons[name], 207, 48, 2.85)
            for j, x in enumerate((35, 560)):
                s += group(
                    icons[
                        (
                            ["fish", "boat", "star"]
                            if name in ("boat", "fish")
                            else ["tree", "flower", "gift", "ball"]
                        )[(variant + j) % 3]
                    ],
                    x,
                    208 + 42 * j,
                    1.38,
                )
            for j in range(4):
                s += group(star, 210 + j * 83, 388, 0.55)
            render(f"builtin/paint/assets/page{i}.png", s, 762, 468, True)
Path("builtin/paint/levels.json").write_text(json.dumps(levels, ensure_ascii=False))
for k, icon in [("english", "book"), ("paint", "flower"), ("sklep", "bag")]:
    Path("builtin/" + k + "/assets/cover.png").write_bytes(
        Path("assets/card-" + icon + ".png").read_bytes()
    )
