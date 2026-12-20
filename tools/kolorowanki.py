"""Dwadzieścia autorskich plansz. Rysunki zachowują stałe identyfikatory zapisów."""

import json
import math
from pathlib import Path

import cairosvg

INK = "#193952"
folder = Path("builtin/paint")
titles = []


def p(d, f="white"):
    return f'<path d="{d}" fill="{f}"/>'


def line(d):
    return p(d, "none")


def oval(x, y, a, b=None, f="white"):
    return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b or a}" fill="{f}"/>'


def box(x, y, w, h, r=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>'


def at(x, y, s, angle=0, k=1):
    return f'<g transform="translate({x} {y}) rotate({angle}) scale({k})">{s}</g>'


def ring(x, y, r):
    return oval(x, y, r) + oval(x, y, r * 0.68) + oval(x, y, r * 0.22)


def face(x, y, w):
    s = ""
    for d in (-1, 1):
        s += (
            oval(d * 46, 0, 10, 14, INK)
            + oval(d * 43, -4, 3, 3, "white").replace(
                "<ellipse ", '<ellipse stroke="none" '
            )
            + oval(d * 68, 21, 15, 9)
        )
    return at(x, y, s + line("M-20 23 Q0 49 20 23"), 0, w)


def star(x, y, r):
    return p(
        "M"
        + "L".join(
            f"{x + math.sin(i * math.pi / 5) * r * (0.51 if i % 2 else 1)} {y - math.cos(i * math.pi / 5) * r * (0.51 if i % 2 else 1)}"
            for i in range(10)
        )
        + "Z"
    )


def cloud(x, y, k=1):
    return at(
        x,
        y,
        p(
            "M-60 20 C-99 18 -86 -33 -52 -20 C-48 -69 27 -70 26 -20 C74 -56 99 20 54 20Z"
        ),
        0,
        k,
    )


def bloom(x, y, k=1):
    return at(
        x,
        y,
        "".join(at(0, 0, oval(0, -29, 15, 26), i * 60) for i in range(6))
        + oval(0, 0, 24),
        0,
        k,
    )


def leaf(x, y, angle):
    return at(x, y, p("M0 0Q-12 -54 0 -81Q44 -29 0 0Z") + line("M0 0 L6 -48"), angle)


def waves(y):
    return p(f"M-5 {y}" + ("q32 34 65 0" * 12) + "V480H-5Z")


def heart(x, y, k):
    return at(x, y, p("M0 30C-76 -13 -24 -54 0 -23C24 -54 76 -13 0 30Z"), 0, k)


def page(name, s):
    data = f'<svg xmlns="http://www.w3.org/2000/svg" width="762" height="468" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="white">{s}</svg>'
    cairosvg.svg2png(
        bytestring=data.encode(),
        write_to=str(folder / "assets" / f"new{len(titles)}.png"),
    )
    titles.append(name)


# Zwierzęta
s = heart(85, 106, 1.1) + heart(656, 151, 0.9) + heart(578, 65, 0.66)
s += p("M502 308 C737 386 655 175 719 229 S707 461 471 396Z")
s += p("M209 162L194 42L306 97Q376 66 455 97L553 42L541 162 C658 363 112 366 209 162Z")
s += p("M226 130L217 76L272 106Z") + p("M481 106L531 76L519 130Z")
s += line("M338 87l13 42 21 -49 22 49 15 -44") + face(374, 172, 1.5)
s += p("M358 192Q374 184 390 192L374 206Z")
for sign in [-1, 1]:
    for j in [-1, 0, 1]:
        s += line(f"M{374 + sign * 116} {212 + j * 13} l{sign * 83} {j * 15}")
s += p("M147 290H601L526 439H214Z")
for j in range(1, 8):
    s += line(f"M{148 + 56 * j} 293L{214 + j * 39} 438")
s += line("M169 339H575 M193 390H550") + box(130, 271, 482, 39, 17)
for x in (267, 479):
    s += oval(x, 281, 45, 33) + line(f"M{x - 10} 311v-16m21 0v16")
s += oval(92, 370, 61) + line(
    "M47 330q13 62 99 65M36 354q22 59 92 65M54 414q74 -9 83 -82"
)
page("Kotek w koszyku", s)
s = cloud(138, 89) + cloud(615, 61, 0.8) + waves(345)
s += p(
    "M527 265C620 298 585 210 556 173Q619 138 648 203Q673 139 737 173Q710 247 668 246C653 377 513 408 323 402C7 400 56 149 231 145C423 121 427 253 527 265Z"
)
s += (
    line("M104 305 Q234 368 373 292 Q531 417 641 319")
    + oval(239, 219, 14, 17, INK)
    + oval(282, 250, 27, 15)
)
s += p("M365 274Q444 253 458 323Q386 351 365 274Z")
s += p(
    "M291 147C276 39 186 106 233 55Q268 20 307 97Q358 -4 410 52C447 100 336 28 315 146Z"
)
s += waves(389) + waves(438)
for x, y in [(60, 228), (424, 117), (496, 163), (70, 153)]:
    s += oval(x, y, 18)
page("Wieloryb i fontanna", s)
s = ""
for j in range(-4, 5):
    s += at(
        381,
        353,
        oval(0, -150, 76, 165) + oval(0, -244, 42, 49) + oval(0, -244, 23),
        j * 21,
    )
s += line("M346 395L323 445H282M413 395L439 445H474")
s += oval(381, 333, 118, 87) + oval(381, 233, 80, 76)
s += face(381, 215, 0.85) + p("M359 226H403L381 260Z") + heart(381, 335, 1.5)
for j in (-1, 0, 1):
    s += line(f"M381 158L{381 + j * 35} 114") + oval(381 + j * 35, 111, 12)
page("Paw i jego pióra", s)
s = ""
for j in [-1, 1]:
    wing = p("M0 0 C122 -254 396 -188 209 4 C389 148 77 236 0 40Z")
    wing += (
        line("M0 14L210 4")
        + oval(166, -69, 59, 46)
        + heart(147, 92, 1.2)
        + oval(77, -25, 19)
    )
    s += f'<g transform="translate(381 210) scale({j} 1)">{wing}</g>'
    x = 381 + j * 58
    s += line(f"M381 118Q381 43 {x} 37") + oval(x, 36, 13)
s += (
    oval(381, 243, 40, 130)
    + line("M341 220H421 M341 260H421 M346 305H416")
    + oval(381, 141, 66)
    + face(381, 127, 0.68)
)
for x in (57, 224, 381, 553, 706):
    s += bloom(x, 413, 0.82)
page("Motyl nad łąką", s)
s = cloud(152, 70, 0.85) + p("M-5 376Q157 321 377 382T780 363V480H-5Z")
for j in range(5):
    s += p(f"M{172 + j * 62} 238l25 -84 61 66Z")
s += p(
    "M472 350Q455 390 330 388Q150 383 38 244Q105 292 147 255C189 185 337 158 406 219Q471 266 447 124C415 -7 695 3 675 156Q650 226 546 176Q589 321 472 350Z"
)
s += oval(567, 101, 12, 16, INK) + line("M579 141Q619 172 662 136") + oval(643, 110, 7)
for x in [240, 422]:
    s += box(x, 320, 78, 110, 27) + line(f"M{x + 18} 423v-19m22 22v-19")
for x, y in [(200, 274), (277, 245), (348, 284), (504, 149), (506, 212)]:
    s += oval(x, y, 23)
s += bloom(667, 350) + line("M667 404v46") + leaf(667, 443, 55)
page("Mały dinozaur", s)

# Wyprawy
s = oval(157, 122, 75) + at(157, 122, oval(0, 0, 122, 22), -27)
for x, y, z in [
    (88, 296, 29),
    (266, 39, 26),
    (699, 100, 37),
    (474, 385, 29),
    (613, 305, 47),
    (385, 348, 21),
    (258, 255, 32),
]:
    s += star(x, y, z)
s += at(
    418,
    196,
    p("M-47 20Q-138 78 -118 148L0 99L118 148Q138 78 47 20Z")
    + p("M-38 112Q-65 172 0 230Q65 172 38 112Z")
    + p("M0 191Q-34 154 0 129Q34 154 0 191Z")
    + p("M0 -201Q97 -132 60 113H-60Q-97 -132 0 -201Z")
    + line("M-54 -118H54M-63 81H63")
    + ring(0, -19, 52),
    37,
)
page("Lot na Księżyc", s)
s = cloud(148, 78) + cloud(580, 124) + box(201, 211, 361, 216) + box(301, 122, 161, 142)
for x, y in [(198, 192), (564, 192), (381, 111)]:
    s += line(f"M{x} {y - 62}v-37") + p(f"M{x} {y - 99}l68 15 -68 14Z")
    if x != 381:
        s += box(x - 78, y, 156, 244)
    s += p(f"M{x - 98} {y}l98 -79 98 79Z") + box(x - 26, y + 26, 52, 74, 25)
s += (
    p("M274 430V307A107 96 0 0 1 488 307V430Z")
    + line("M381 216V429")
    + ring(351, 349, 12)
    + ring(411, 349, 12)
)
for x in (48, 710):
    s += bloom(x, 377, 0.75) + line(f"M{x} 420v45")
page("Zamek księżniczki", s)
s = oval(386, 96, 55) + cloud(161, 96, 0.86) + waves(361)
s += p("M498 372L539 131H655L695 372Z") + line("M530 191H665M520 252H675M507 319H686")
s += box(524, 79, 148, 65) + p("M508 79L597 17L686 79Z") + ring(597, 108, 24)
s += (
    line("M264 364V99")
    + p("M264 102l-89 14 89 16Z")
    + p("M246 150Q150 187 42 320H246Z")
    + p("M285 135L435 320H285Z")
)
s += p("M28 342H469L387 430H96Z")
for x in [123, 195, 267, 339]:
    s += oval(x, 377, 19)
page("Żaglówka i latarnia", s + waves(408) + waves(448))
s = cloud(108, 150) + cloud(636, 302, 1.12) + cloud(97, 382, 0.9) + cloud(640, 65)
s += p("M308 299C-70 -55 820 -55 454 299Z") + line(
    "M308 300C130 93 316 21 381 31C458 22 630 93 454 299M381 29V300"
)
s += (
    line("M306 300L333 376M456 300L429 376M381 299V376")
    + box(308, 373, 146, 69)
    + box(297, 360, 168, 26)
)
s += heart(381, 163, 1.96) + line("M170 119Q245 171 311 148 M451 148Q529 171 594 119")
page("Balon z sercem", s)
s = cloud(100, 77, 0.61) + cloud(214, 49, 0.46) + line("M0 419H762M0 440H762")
s += (
    box(32, 242, 196, 123)
    + box(221, 242, 184, 123)
    + box(417, 157, 150, 207)
    + box(558, 206, 151, 154)
)
s += (
    box(393, 130, 194, 41)
    + box(446, 190, 92, 94)
    + box(613, 129, 56, 77)
    + box(599, 108, 83, 31)
    + p("M695 328L751 413H694Z")
)
for x in [77, 161, 269, 352, 477, 649]:
    s += ring(x, 373, 44)
for x in [120, 312]:
    s += star(x, 300, 42)
for i in range(4):
    s += oval(600 - i * 60, 60 - i * 6, 21 + i * 4)
s += ring(648, 266, 30) + face(490, 227, 0.47)
page("Ciuchcia", s)

# W ogrodzie i przy stole
s = box(344, 315, 72, 105)
for x, y in [(89, 86), (582, 43), (694, 267), (133, 225), (241, 62), (613, 148)]:
    s += star(x, y, 25)
for y, w in [(357, 237), (257, 191), (161, 147)]:
    s += p(f"M{381 - w} {y}L381 {y - 131}L{381 + w} {y}Z")
    for dx in [-1, 0, 1]:
        s += oval(381 + dx * w * 0.44, y - 30, 18)
s += star(381, 55, 47)
for x in [79, 504]:
    s += (
        box(x, 352, 177, 91)
        + box(x - 5, 335, 188, 35)
        + box(x + 71, 334, 32, 110)
        + heart(x + 89, 319, 0.61)
    )
page("Choinka i prezenty", s)
s = oval(381, 406, 327, 43)
for i in range(5):
    s += box(245 + 68 * i, 87, 25, 103) + p(
        f"M{257 + i * 68} 77q-35 -7 0 -55q35 48 0 55Z"
    )
s += box(168, 167, 426, 110, 20) + box(103, 262, 556, 142, 20)
s += p("M103 291Q103 258 142 258H616Q657 258 659 291" + ("q-35 66 -69 0" * 8) + "Z")
for x in range(197, 645, 92):
    s += heart(x, 361, 0.67)
for x in range(221, 585, 81):
    s += oval(x, 212, 27)
for x in [78, 684]:
    s += star(x, 86, 44) + star(x, 192, 25)
page("Tort urodzinowy", s)
s = at(
    480,
    183,
    box(-26, -166, 52, 235) + line("M-24 -106L24 -141M-24 -51L24 -86M-24 4L24 -31"),
    27,
)
s += box(350, 294, 61, 125) + oval(380, 421, 132, 22)
for x, y in [(291, 198), (471, 202), (380, 144)]:
    s += oval(x, y, 96)
    for dx, dy in [(-24, -34), (23, -11), (-24, 17)]:
        s += oval(x + dx, y + dy, 8)
s += line("M380 50Q389 24 432 21") + oval(373, 57, 27)
s += p("M158 218H604C604 421 158 421 158 218Z") + line("M171 279H591")
for x in (97, 663):
    s += bloom(x, 156, 0.85) + heart(x, 321, 1.26)
page("Lody w pucharku", s)
s = cloud(230, 56, 0.85) + cloud(609, 59)
for x, y, h in [(139, 216, 1.95), (380, 146, 2.4), (616, 254, 1.8)]:
    s += (
        line(f"M{x} {y}V468")
        + leaf(x, 410, -64)
        + leaf(x, 435, 58)
        + bloom(x, y, h)
        + face(x, y - 8, 0.49)
    )
page("Słoneczniki", s)
s = cloud(122, 112) + cloud(637, 77) + p("M-5 372Q376 300 769 372V480H-5Z")
s += box(194, 199, 370, 211, 67) + box(297, 264, 135, 150, 60) + oval(399, 349, 10)
for x in (244, 499):
    s += oval(x, 292, 32) + line(f"M{x} 260v64M{x - 32} 292h64")
s += p("M116 214C130 -31 635 -31 646 214Z")
for x, y, r in [(224, 163, 35), (370, 98, 57), (512, 144, 31)]:
    s += oval(x, y, r)
for x in [78, 670]:
    s += line(f"M{x} 327V412") + bloom(x, 293, 1.08)
page("Domek muchomorka", s)

# Na podwórku
s = line("M381 101V51") + oval(381, 40, 20)
for x in (302, 459):
    s += box(x - 36, 306, 72, 115) + box(x - 58, 393, 116, 50, 21)
s += (
    box(252, 199, 258, 169, 32)
    + box(189, 95, 381, 92, 22)
    + box(226, 69, 310, 159, 38)
    + face(381, 139, 1.38)
    + heart(380, 301, 1.36)
)
for x in (301, 461):
    s += oval(x, 276, 19) + oval(x, 329, 15)
for x, j in [(252, -1), (510, 1)]:
    s += (
        at(
            x,
            267,
            p("M0 0L95 28L130 -51L158 -30L119 72L0 39Z")
            + oval(147, -36, 38)
            + oval(147, -36, 16)
            + oval(104, 48, 20),
            0,
            1,
        )
        if j == 1
        else p("M252 267L157 295L122 216L94 237L133 339L252 306Z")
        + ring(105, 231, 38)
        + oval(148, 315, 20)
    )
page("Robot pomocnik", s + star(120, 74, 41) + star(640, 91, 31))
s = line("M381 211L257 450H506Z")
for j in range(8):
    a = j * math.tau / 8
    s += line(f"M381 212L{381 + 181 * math.cos(a)} {212 + 181 * math.sin(a)}")
s += '<circle cx="381" cy="212" r="181" fill="none"/>'
for j in range(8):
    a = j * math.tau / 8
    s += at(
        381 + 181 * math.cos(a),
        212 + 181 * math.sin(a),
        line("M-38 27L0 -12L38 27") + box(-49, 17, 98, 42, 18) + oval(0, 35, 12),
    )
page(
    "Diabelski młyn",
    s + ring(381, 212, 51) + cloud(95, 89, 0.85) + cloud(656, 345, 0.9),
)
s = p("M0 382Q389 436 762 366V410Q364 466 0 428Z") + oval(380, 262, 164, 151)
for x in [250, 508]:
    s += oval(x, 284, 50, 96)
s += p(
    "M213 128L193 34L305 72Q383 36 469 72L561 34L544 132Q587 248 380 259Q170 252 213 128Z"
)
for x in [311, 455]:
    s += (
        oval(x, 154, 69)
        + oval(x, 154, 41)
        + oval(x, 158, 20, 20, INK)
        + oval(x + 4, 149, 8)
    )
s += p("M354 203L379 239L407 203Z")
for x in [316, 386, 456]:
    s += line(f"M{x - 27} 291q26 51 51 0") + oval(x, 394, 26, 22)
page(
    "Sowa na gałęzi",
    s
    + leaf(76, 391, 21)
    + leaf(90, 394, 72)
    + leaf(604, 395, 28)
    + leaf(616, 396, 76)
    + star(87, 109, 45)
    + star(662, 147, 29),
)
s = (
    cloud(621, 88)
    + cloud(134, 61)
    + p("M-3 371 Q382 310 771 371V487H-3Z")
    + box(149, 201, 506, 158, 31)
)
s += (
    box(162, 89, 222, 192)
    + box(138, 66, 270, 42)
    + box(188, 129, 154, 91)
    + box(511, 128, 40, 72)
    + box(497, 105, 68, 31)
)
for x in range(423, 625, 46):
    s += box(x, 227, 23, 63)
s += ring(227, 319, 113) + ring(566, 355, 78) + bloom(680, 370, 0.8)
page("Traktor na polu", s)
s = cloud(136, 76, 0.82) + cloud(616, 114) + waves(351) + oval(383, 384, 294, 61)
for x in (230, 527):
    s += oval(x, 317, 77, 65)
s += oval(380, 277, 137, 112) + oval(380, 317, 73, 55) + oval(380, 197, 196, 94)
for x in (285, 475):
    s += (
        oval(x, 124, 70)
        + oval(x, 124, 37)
        + oval(x, 124, 19, 19, INK)
        + oval(x - 5, 117, 6)
    )
s += line("M277 214Q380 307 483 214") + oval(363, 190, 6) + oval(395, 190, 6)
for x in (249, 512):
    s += oval(x, 375, 52, 28)
for x in (55, 692):
    s += bloom(x, 299, 0.9)
page("Żaba na stawie", s)
assert len(set(titles)) == 20
(folder / "sheets.json").write_text(
    json.dumps(titles, ensure_ascii=False, indent=2) + "\n"
)
