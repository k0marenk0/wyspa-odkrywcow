"""Dwujęzyczne karty i zadania ze słuchu w dodatkowych lekcjach."""

import json
import math
import random

import pygame as pg

from core.ui import BLUE, GOLD, INK, MILK, MINT, WHITE, stamp

TINT = (
    "#ffcda6",
    "#b7e9f4",
    "#b5efca",
    "#f9d1df",
    "#c2d8fa",
    "#ffe58b",
    "#bce4ff",
    "#bcecc4",
)
# Kontury orientacyjne na mapie świata. Przy wyborze zwierząt przypominamy kontynent.
LAND = {
    "NA": [
        (9, 24),
        (36, 12),
        (69, 15),
        (91, 25),
        (80, 40),
        (68, 43),
        (58, 55),
        (69, 67),
        (58, 67),
        (36, 50),
        (24, 30),
        (10, 32),
    ],
    "SA": [
        (66, 62),
        (87, 65),
        (104, 79),
        (89, 99),
        (79, 124),
        (71, 114),
        (70, 90),
        (58, 75),
    ],
    "EU": [
        (126, 37),
        (140, 24),
        (144, 14),
        (157, 15),
        (164, 31),
        (157, 48),
        (141, 44),
        (125, 50),
        (122, 42),
    ],
    "AS": [
        (157, 15),
        (193, 9),
        (230, 13),
        (275, 19),
        (258, 29),
        (236, 29),
        (232, 46),
        (211, 56),
        (211, 73),
        (197, 66),
        (189, 55),
        (182, 70),
        (171, 53),
        (161, 59),
        (151, 47),
        (164, 31),
    ],
    "AF": [
        (120, 49),
        (137, 45),
        (153, 51),
        (165, 68),
        (176, 65),
        (162, 81),
        (152, 106),
        (141, 107),
        (135, 85),
        (118, 80),
        (109, 64),
    ],
    "AU": [
        (222, 90),
        (242, 80),
        (249, 86),
        (254, 79),
        (267, 102),
        (256, 113),
        (232, 106),
        (218, 109),
    ],
    "AN": [
        (14, 138),
        (47, 133),
        (67, 124),
        (66, 134),
        (116, 130),
        (153, 134),
        (204, 126),
        (245, 130),
        (281, 139),
        (259, 145),
        (32, 145),
    ],
}


def world(u, code, x, y, w):
    scale = w / 290
    u.panel(x, y, w, round(w * 0.54), "#9edff0", 16, INK, 0)
    for k in [v for v in LAND if v != code] + [code]:
        points = [(x + (a - 145) * scale, y + (b - 75) * scale) for a, b in LAND[k]]
        pg.draw.polygon(u.screen, "#fc7b46" if k == code else "#fff6cf", points)
        pg.draw.lines(
            u.screen,
            INK if k == code else BLUE,
            True,
            points,
            max(1, round(scale * 1.6)),
        )


def clock_minutes(value):
    h, m = map(int, value.split(":"))
    return (h * 60 + m) % 720


def clock(u, value, x, y, r, offset=0):
    h, m = divmod(clock_minutes(value) + offset, 60)
    s = u.screen
    for radius, col in [(r, INK), (r - 4, "#fe9550"), (r - 11, INK), (r - 14, WHITE)]:
        pg.draw.circle(s, col, (x, y), radius)

    def pt(k, a):
        return x + k * math.sin(math.tau * a), y - k * math.cos(math.tau * a)

    for j in range(60):
        pg.draw.line(
            s, BLUE, pt(r - 15, j / 60), pt(r - 19 if j % 5 == 0 else r - 16, j / 60), 2
        )
    for j in range(1, 13):
        u.text(j, *pt(r - 30, j / 12), int(r * 0.19))
    for angle, length, col, size in [
        ((h + m / 60) / 12, 0.36, "#da4a38", 9),
        (m / 60, 0.60, "#157aa0", 6),
    ]:
        end = pt(r * length, angle)
        pg.draw.line(s, col, (x, y), end, size)
        pg.draw.circle(s, col, end, size // 2)
    pg.draw.circle(s, INK, (x, y), 7)


class Atlas:
    def __init__(self, ctx, state):
        self.ctx = ctx
        self.offset = 0
        self.elapsed = 0
        self.topics = json.loads((ctx.folder / "topics.json").read_text("utf8"))
        self.done = set(state.get("known", []))
        self.topic = state.get("topic", 0)
        self.index = state.get("card", 0)
        self.bad = None
        if not (
            0 <= self.topic < len(self.topics) and 0 <= self.index < len(self.cards)
        ):
            raise ValueError("Karta")

    @property
    def cards(self):
        return self.topics[self.topic]["cards"]

    @property
    def group(self):
        return self.topics[self.topic]

    @property
    def card(self):
        return self.cards[self.index]

    @property
    def place(self):
        return self.topics[4]["cards"][self.index // 3]

    def save(self):
        return dict(known=sorted(self.done), topic=self.topic, card=self.index)

    def options(self):
        r = random.Random(137 * self.topic + self.index)
        from_group = range(len(self.cards))
        if self.group["kind"] == "animals":
            first = self.index // 3 * 3
            from_group = range(first, first + 3)
        idx = [self.index] + r.sample([i for i in from_group if i != self.index], 2)
        r.shuffle(idx)
        return idx

    def prompt(self, v):
        if v == "menu":
            return "Angielski • wybierz lekcję", "wybor-jezyka", 1
        if v == "places":
            return "Zwierzęta • wybierz kontynent", "atlas-mapa", 1
        if v == "end":
            return "Brawo! " + self.group["title"], "atlas-gratulacje", 3
        title = (
            self.group["title"]
            + "   •   "
            + str(self.index + 1)
            + " / "
            + str(len(self.cards))
        )
        if v == "again":
            title = "Powtórz jak echo"
        return title, self.card[3], {"learn": 1, "quiz": 2, "again": 3}[v]

    def action(self, v, k):
        self.offset = 0
        if k == "menu":
            return "menu"
        if k.startswith("group:"):
            self.topic = int(k[6:])
            self.index = 0
            return "places" if self.topic == 5 else "learn"
        if k.startswith("area:"):
            self.index = int(k[5:]) * 3
            return "learn"
        if k == "places":
            return "places"
        if k == "region":
            self.ctx.say(self.place[3])
        if k == "hear":
            self.ctx.say(self.card[3])
        if k == "quiz":
            self.bad = None
            self.index = self.index - self.index % 3 if self.topic == 5 else 0
            return "quiz"
        if k == "learn":
            return "learn"
        if v == "learn" and k in ("left", "right"):
            previous = self.card[2]
            self.index = (self.index + (1 if k == "right" else -1)) % len(self.cards)
            if self.group["kind"] == "clock" and not self.ctx.option("still"):
                self.offset = (
                    clock_minutes(previous) - clock_minutes(self.card[2]) + 360
                ) % 720 - 360
                self.elapsed = 0
        if v == "quiz" and k.startswith("answer:"):
            j = int(k.split(":")[1])
            if j == self.index:
                self.ctx.result(True)
                self.done.add(self.card[3])
                self.bad = None
                return "again"
            self.bad = j
            self.ctx.miss(detail="Wybrano " + self.cards[j][1])
        if v == "again" and k == "next":
            if self.index == len(self.cards) - 1 or (
                self.topic == 5 and self.index % 3 == 2
            ):
                return "end"
            self.index += 1
            return "quiz"
        return v

    def picture(self, u, j, x, y, large=False):
        en, pl, image, _, _ = self.cards[j]
        kind = self.group["kind"]
        if kind == "clock":
            t = min(1, self.elapsed / max(0.55, abs(self.offset) / 135))
            offset = self.offset * (1 - t * t * (3 - 2 * t)) if large else 0
            clock(u, image, x, y, 115 if large else 88, offset)
        elif kind == "map":
            world(u, image, x, y, 376 if large else 262)
        elif kind in ("week", "month", "date"):
            w, h = (241, 212) if large else (180, 154)
            u.panel(x, y, w, h, WHITE, 20)
            u.panel(x, y - h // 2 + 24, w, 50, "#ff9b83", 15, INK, 0)
            for dx in (-w // 3, w // 3):
                u.panel(x + dx, y - h // 2 + 3, 15, 32, INK, 7, INK, 0)
            u.text(
                {"week": "dzień", "month": "miesiąc", "date": pl.split()[-1]}[kind],
                x,
                y - h // 2 + 27,
                23,
                INK,
                w - 10,
            )
            u.text(image, x, y + 22, 85 if large else 62)
            if kind == "week":
                for k in range(1, 8):
                    pg.draw.circle(
                        u.screen,
                        BLUE if str(k) == image else "#c1d9e3",
                        (x + (k - 4) * 20, y + h // 2 - 17),
                        7,
                    )
        else:
            u.pic(stamp(image), x, y, 221 if large else 158)

    def draw(self, u, v):
        u.bg("sea")
        if v == "menu":
            for j, label in enumerate(["Pierwsze słowa", "Alfabet", "Zwroty"]):
                u.button(
                    "classic:" + str(j),
                    190 + j * 322,
                    145,
                    300,
                    78,
                    label,
                    stamp(["📚", "🔤", "💌"][j]),
                    GOLD,
                    23,
                )
            for j, group in enumerate(self.topics):
                x, y = 143 + 246 * (j % 4), 282 + j // 4 * 183
                u.button("group:" + str(j), x, y, 229, 169, fill=TINT[j])
                u.pic(stamp(group["icon"]), x, y - 30, 87)
                u.text(group["title"], x, y + 27, 22, INK, 216)
                count = sum(card[3] in self.done for card in group["cards"])
                u.text(f"{count} / {len(group['cards'])}", x, y + 60, 18, BLUE)
            return
        u.button("menu", 144, 139, 243, 69, "Lekcje", "grid", GOLD)
        if v == "places":
            for j, (_, pl, code, _, _) in enumerate(self.topics[4]["cards"]):
                x, y = 143 + 246 * (j % 4), 276 + j // 4 * 193
                u.button(f"area:{j}", x, y, 229, 176)
                world(u, code, x, y - 21, 181)
                u.text(pl, x, y + 55, 22, INK, 208)
                if all(c[3] in self.done for c in self.cards[j * 3 : j * 3 + 3]):
                    u.pic("star", x + 88, y - 58, 48)
            u.pic("otter", 872, 454, 157)
            return
        if self.topic == 5:
            u.button("places", 877, 139, 252, 69, "Kontynenty", stamp("🌏"), MINT)
        if v == "end":
            u.panel(512, 316, 682, 258)
            u.pic("star", 512, 273, 126)
            u.text(
                "Świetnie!  •  "
                + (self.place[1] if self.topic == 5 else self.group["title"]),
                512,
                389,
                32,
                INK,
                625,
            )
            u.button("quiz", 323, 523, 332, 87, "Jeszcze raz", "undo")
            u.button(
                "places" if self.topic == 5 else "menu",
                696,
                523,
                332,
                87,
                "Kolejna lekcja",
                "right",
                MINT,
            )
            return
        en, pl, _, voice, _ = self.card
        if v in ("learn", "again"):
            u.panel(512, 326, 942, 280, MILK)
            self.picture(u, self.index, 293, 323, True)
            u.text(en, 716, 260, 36, INK, 465)
            u.text(pl, 716, 312, 29, BLUE, 456)
            u.button("hear", 716, 393, 296, 73, "Posłuchaj", "sound", GOLD)
            if self.topic == 5:
                u.button(
                    "region",
                    509,
                    139,
                    441,
                    69,
                    self.place[0] + "  •  " + self.place[1],
                    "sound",
                    WHITE,
                    21,
                )
            else:
                u.text(
                    self.group["lesson"]
                    if v == "learn"
                    else "Powtórz na głos, jeśli chcesz.",
                    636,
                    138,
                    22,
                    MILK,
                    694,
                    3,
                )
            if v == "learn":
                u.button("left", 186, 534, 196, 81, "Wstecz", "left")
                u.button("quiz", 512, 534, 393, 81, "Zagraj ze słuchu", "play", MINT)
                u.button("right", 839, 534, 196, 81, "Dalej", "right")
            else:
                u.button("next", 512, 534, 340, 81, "Dalej", "right", MINT)
                u.hint("next")
        else:
            u.button("hear", 512, 143, 302, 78, "Posłuchaj", "sound", GOLD)
            muted = not self.ctx.app.sound.ok or not self.ctx.app.sound.level("voice")
            u.text(
                en
                if muted
                else "Spróbuj jeszcze raz"
                if self.bad is not None
                else "Która karta pasuje?",
                512,
                215,
                29,
                MILK,
                920,
                3,
            )
            for i, j in enumerate(self.options()):
                key = "answer:" + str(j)
                x = 188 + 324 * i
                u.button(
                    key, x, 378, 303, 262, fill="#ffd1bc" if self.bad == j else MILK
                )
                self.picture(u, j, x, 348)
                u.text(self.cards[j][1], x, 468, 26, INK, 281)
                if j == self.index:
                    u.hint(key)
            u.button("learn", 512, 553, 320, 65, "Wróć do kart", "left")
