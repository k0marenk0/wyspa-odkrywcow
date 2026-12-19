"""Bruno's workshop. One narrated postcard per mission, then a hands-on build."""

import json
import math

import pygame as pg

from core.ui import BLUE, CORAL, GOLD, INK, MILK, MINT, WHITE, font

from . import drawing as art
from .lab import BONUS, Lab
from .model import CHAPTERS, LENGTHS, NAMES, PARTS, REWARDS, plan, radius

ICONS = ("long", "lever", "handle", "cart", "pulley", "cog", "wind")
COLORS = ("#ffe192", "#bde9dc", "#ffc49e", "#bef1ff", "#ffc2b8", "#d6d3ff", "#cdec97")
DARK = "#12646a"
ICE = "#d9f6fc"


def wrap(u, words, x, y, w, size=23, col=INK):
    lines = []
    for word in words.split():
        if not lines or font(size).size(lines[-1] + " " + word)[0] > w:
            lines.append(word)
        else:
            lines[-1] += " " + word
    for i, line in enumerate(lines):
        u.text(line, x, y + (i - (len(lines) - 1) / 2) * (size + 3), size, col, w)


def preview(u, index, x, y, w, t):
    p = plan(index)
    image = art.scene(p, p.solutions[0], t)
    u.panel(x, y, w + 14, w // 2 + 14, WHITE, 11, INK, 2)
    u.screen.blit(
        pg.transform.smoothscale(image, (w, w // 2)), (x - w // 2, y - w // 4)
    )


def token_button(u, token, x, w, selected):
    key = "take:" + token
    u.panel(x, 541, w, 93, GOLD if selected else MILK, 18)
    u.pic(art.icon(token), x, 528, w - 20, 51)
    u.text(PARTS[token], x, 568, 19, INK, w - 10)
    u.hit(key, x, 541, w, 93)


class Game:
    pointer_keys = ("bench", "crank")
    cursor_key = "bench"

    def __init__(self, ctx, state):
        self.ctx = ctx
        self.levels = json.loads((ctx.folder / "levels.json").read_text("utf8"))
        self.bruno = ctx.app.catalog[ctx.app.key]["image"]
        self.bg = pg.transform.smoothscale(
            pg.image.load(str(ctx.folder / "assets/window.png")).convert(), (1066, 600)
        )
        state = state or {}
        self.done = set(state.get("done", [])).intersection(range(49))
        self.index = state.get("task", 0)
        self.p = plan(self.index)
        self.chapter = self.p.c
        self.hard = self.p.n >= LENGTHS[self.chapter] - 2
        self.drafts = state.get("drafts", {})
        self.placed = self.load_draft()
        self.saves = state.get("saves", [[], Lab.example(), []])
        self.last = state.get("last", "")
        self.lab = None
        self.view = "hub"
        self.pick = None
        self.info = ""
        self.history = []
        self.new_prize = False
        self.taught = state.get("taught", False)
        self.build_voice = None
        self.lab_voice = "free"
        self.time = self.t = 0
        self.ok = True
        self.angle = None
        self.turned = 0

    def load_draft(self):
        return {
            k: tuple(v)
            for k, v in self.drafts.get(str(self.index), {}).items()
            if k in self.p.slots
            and v[0] in self.p.slots[k]
            and 0 <= v[1] < len(self.p.points[k])
        }

    def save(self):
        return dict(
            version=1,
            taught=self.taught,
            done=sorted(self.done),
            task=self.index,
            drafts=self.drafts,
            saves=self.saves,
            last=self.last,
        )

    def earned(self, c):
        return self.done.issuperset(CHAPTERS[c])

    def open_at(self, target):
        if target == "prizes":
            self.view = "prizes"
        elif self.last.startswith("lab:"):
            self.action(self.last)
        elif self.last == "task":
            self.start(self.index)
        elif self.last == "win":
            self.start((self.index + 1) % 49)

    def start(self, i, replay=False):
        self.index = i
        self.p = plan(i)
        self.chapter = self.p.c
        self.hard = self.p.n >= LENGTHS[self.chapter] - 2
        self.history = []
        self.placed = {} if replay else self.load_draft()
        self.last = "task"
        self.view = "intro"
        self.info = ""
        self.pick = None
        self.t = 0
        self.ok = True
        self.time = 0
        self.ctx.checkpoint()

    @property
    def task(self):
        return self.levels[self.index]

    def report_task(self):
        if self.view in ("build", "run", "turn"):
            return NAMES[self.p.c], self.task["title"]

    def prompt(self):
        v = self.view
        if v in ("intro", "build", "turn", "run", "win"):
            title = str(self.index + 1) + "  •  " + self.task["title"]
            if v == "intro":
                return title, "bruno-task" + str(self.index), 1
            if v == "build":
                return title, self.build_voice, 2
            if v == "turn":
                return title, "bruno-turn", 3
            if v == "run":
                return title, None, 3
            return (
                "Brawo!  •  " + self.task["title"],
                "bruno-port"
                if self.new_prize
                else "bruno-balanced"
                if self.index in (8, 9)
                else "bruno-win" + str(self.p.c),
                3,
            )
        name = "Wyzwania Bruna" if self.hard else "Szkoła wynalazców"
        title, voice = {
            "hub": ("Warsztat Małej Wynalazczyni", "hi"),
            "book": (name, "hard" if self.hard else "learn"),
            "levels": (name + "  •  " + NAMES[self.chapter], "choice"),
            "prizes": ("Moje maszyny w porcie", "prize"),
            "show": (REWARDS[self.chapter], None),
            "gallery": ("Moje budowle", "gallery"),
            "lab": ("Mój warsztat", self.lab_voice),
        }[v]
        return title, ("bruno-" + voice if voice else None), 1

    def tip(self):
        if self.view == "build":
            if not self.p.hint(self.placed):
                return "bruno-ready"
            if self.pick:
                return "bruno-stick"
            return "bruno-drag"
        return self.prompt()[1]

    def action(self, k):
        v = self.view
        if k in ("hub", "book", "levels", "gallery", "prizes"):
            self.lab = None
            self.view = k
            self.time = 0
        elif k in ("school", "hard"):
            self.hard = k == "hard"
            self.view = "book"
        elif k == "resume":
            self.open_at("last")
        elif k.startswith("chapter:"):
            self.chapter = int(k.split(":")[1])
            self.view = "levels"
        elif k.startswith("prize:"):
            c = int(k.split(":")[1])
            self.chapter = c
            if self.earned(c):
                self.time = 0
                self.view = "show"
            else:
                self.hard = self.done.issuperset(CHAPTERS[c][:-2])
                self.view = "levels"
        elif k.startswith("task:"):
            self.start(int(k.split(":")[1]))
        elif k.startswith("lab:"):
            self.last = k
            self.lab = Lab(
                self.ctx,
                self.saves[int(k.split(":")[1])],
                [BONUS[c] for c in range(7) if self.earned(c)],
            )
            self.lab_voice = "lab" if self.lab.parts == Lab.example() else "free"
            self.view = "lab"
            self.ctx.checkpoint()
        elif v == "lab":
            self.lab.action(k)
        elif k == "begin" and v == "intro":
            self.view = "build"
            self.time = 0
            self.build_voice = (
                "bruno-task" + str(self.index) if self.taught else "bruno-start"
            )
            self.taught = True
            self.ctx.app.progress()
            self.ctx.checkpoint()
        elif k == "again":
            self.start(self.index, True)
        elif k == "next" and v == "win":
            if self.index == 48:
                self.view = "prizes"
            else:
                self.start(self.index + 1)
        elif k == "crank" and v == "turn":
            self.wind(0.125)
        elif v == "build":
            if k == "story":
                # Normal navigation suppresses identical clips. Here replay is explicit.
                if self.build_voice == "bruno-task" + str(self.index):
                    self.ctx.say(self.build_voice)
                self.ctx.app.progress()
                self.time = 0
                self.view = "intro"
            elif k == "undo" and self.history:
                self.placed = self.history.pop()
                self.changed()
            elif k.startswith("take:"):
                t = k.split(":")[1]
                self.pick = t if self.pick != t else None
            elif k.startswith("put:"):
                _, key, j = k.split(":")
                if self.pick:
                    self.put(self.pick, key, int(j))
                elif key in self.placed:
                    token, point = self.placed[key]
                    if point != int(j):
                        self.put(token, key, int(j))
                    else:
                        self.history.append(self.placed.copy())
                        del self.placed[key]
                        self.changed()
                        self.pick = token
                else:
                    self.ctx.assist()
            elif k == "run":
                if self.placed.keys() != self.p.slots.keys():
                    self.ctx.assist()
                    self.info = "Uzupełnij kółka."
                    return
                self.ok, self.info, _ = self.p.assess(self.placed)
                self.pick = None
                self.t = self.turned = 0
                self.view = "turn" if self.ok and self.p.c == 2 else "run"
                self.ctx.app.sound.stop_voice()
                self.ctx.app.progress()

    def changed(self):
        self.history = self.history[-30:]
        self.drafts[str(self.index)] = self.placed.copy()
        self.pick = None
        self.info = ""
        self.ok = True
        self.ctx.app.progress()
        self.ctx.checkpoint()

    def put(self, t, key, j):
        if t not in self.p.slots[key]:
            self.info = "Poszukaj innego kółka."
            self.ctx.assist()
            return
        self.history.append(self.placed.copy())
        if self.placed.get(key) == (t, j):
            self.ctx.assist()
            return
        self.placed[key] = (t, j)
        self.changed()

    def drag(self, src, dest):
        if self.view == "lab" and dest == "bench" and src.startswith("take:"):
            self.lab.add(src.split(":")[1], self.ctx.app.hover)
        if self.view != "build" or not dest.startswith("put:"):
            return
        _, key, j = dest.split(":")
        if src.startswith("take:"):
            self.put(src.split(":")[1], key, int(j))
        elif src.startswith("put:") and src.split(":")[1] == key and key in self.placed:
            self.put(self.placed[key][0], key, int(j))

    def direction(self, dx, dy):
        if self.view == "lab" and self.ctx.app.ui.focus == "bench":
            self.lab.direction(dx, dy)
            return True
        return False

    def wind(self, amount):
        self.ctx.app.progress()
        self.t = min(1.0, self.t + amount)
        if self.t >= 1:
            self.finish()

    def gesture(self, k, pos, phase):
        if self.view == "lab" and k == "bench":
            self.lab.gesture(pos, phase)
        if self.view != "turn" or k != "crank":
            return
        x, y = pos
        angle = math.atan2(y - 224, x - 532)
        if phase == "start":
            self.turned = 0
        else:
            if math.dist(pos, (532, 224)) > 18:
                amount = abs(math.remainder(angle - self.angle, math.tau)) / (
                    2 * math.tau
                )
                self.turned += amount
                self.wind(amount)
            if phase == "end" and self.turned < 0.03:
                self.wind(0.125 - self.turned)
        self.angle = angle

    def finish(self):
        if self.view not in ("run", "turn"):
            return
        if not self.ok:
            self.ctx.miss(detail=self.info)
            self.build_voice = (
                "bruno-force"
                if self.p.c in (0, 1, 2, 4)
                and (self.p.assess(self.placed)[2] or 0) > 0.5
                else "bruno-retry"
            )
            self.view = "build"
            self.t = 0
            return
        self.ctx.result(True)
        self.drafts.pop(str(self.index), None)
        self.new_prize = self.index not in self.done and self.earned_after()
        self.done.add(self.index)
        self.view = "win"
        self.time = 0
        self.last = "win" if self.index != 48 else ""
        self.ctx.complete(str(self.index + 1), final=self.new_prize)

    def earned_after(self):
        return self.done.union({self.index}).issuperset(CHAPTERS[self.p.c])

    def update(self, dt):
        self.time += dt
        if self.view == "lab":
            self.lab.update(dt)
        if self.view == "run":
            self.t = min(
                1,
                self.t
                + dt / (0.6 if self.ctx.option("still") else 2.8 if self.ok else 1.65),
            )
            if self.t >= 1:
                self.finish()

    def draw(self, u):
        u.screen.blit(self.bg, (-21, 0))
        v = self.view
        bob = math.sin(2 * u.t) * 4
        if v == "hub":
            u.pic(self.bruno, 222, 336 + bob, 405, 468)
            u.panel(700, 335, 551, 467, MILK, 38)
            u.text("Ahoj, wynalazczyni!", 700, 148, 37, DARK)
            for i, (k, name, icon, fill) in enumerate(
                [
                    ("school", "Szkoła wynalazców", "lever", MINT),
                    ("hard", "Wyzwania Bruna", "cog", GOLD),
                    ("gallery", "Mój warsztat", "cart", ICE),
                ]
            ):
                y = 223 + 94 * i
                u.button(k, 700, y, 484, 80, name, art.icon(icon), fill, 30)
                u.pic("right", 908, y, 33)
            u.button("prizes", 577, 504, 236, 66, "Maszyny", "star", COLORS[2], 23)
            if self.last:
                u.button("resume", 826, 504, 223, 66, "Graj dalej", "play", MINT, 22)
            else:
                u.text("0 / 49 zadań", 826, 504, 24, BLUE)
        elif v in ("prizes", "book"):
            prizes = v == "prizes"
            for c, group in enumerate(CHAPTERS):
                x, y = 144 + c % 4 * 245, 204 + c // 4 * 230
                earned = self.earned(c)
                entries = group if prizes else group[-2:] if self.hard else group[:-2]
                n = len(self.done.intersection(entries))
                u.panel(x, y, 224, 202, MILK if not prizes or earned else ICE)
                u.hit(("prize:" if prizes else "chapter:") + str(c), x, y, 224, 202)
                art.circ(u.screen, (x, y - 26), 56, COLORS[c], None)
                u.pic(art.icon(ICONS[c]), x, y - 25, 97, 88)
                u.text(REWARDS[c] if prizes else NAMES[c], x, y + 48, 25)
                for j, i in enumerate(entries):
                    u.pic(
                        "star" if i in self.done else "coin",
                        x + 23 * (j - (len(entries) - 1) / 2),
                        y + 79,
                        23 if i in self.done else 13,
                    )
                if earned or (n == len(entries) and not prizes):
                    u.pic("check", x + 77, y - 66, 44)
                elif prizes:
                    u.pic("lock", x + 77, y - 66, 42)
            u.pic(self.bruno, 876, 401 + bob, 155)
            u.button("hub", 876, 514, 216, 74, "Warsztat", "left", GOLD)
        elif v == "levels":
            group = CHAPTERS[self.chapter]
            entries = group[-2:] if self.hard else group[:-2]
            for j, i in enumerate(entries):
                cols = min(3, len(entries))
                x = 512 + 325 * (j % cols - (cols - 1) / 2)
                y = 305 if cols == 2 else 197 + 209 * (j // 3)
                u.panel(x, y, 306, 191, MILK if i not in self.done else MINT)
                u.hit("task:" + str(i), x, y, 306, 191)
                preview(u, i, int(x), y - 17, 232, 0.55)
                u.pic("star" if i in self.done else "play", x - 121, y - 63, 44)
                u.text(
                    str(i + 1) + ". " + self.levels[i]["title"], x, y + 64, 22, INK, 276
                )
            u.button("book", 165, 550, 266, 68, "Rozdziały", "left", MILK)
            u.button(
                "school" if self.hard else "hard",
                800,
                550,
                386,
                68,
                "Szkoła" if self.hard else "Wyzwania Bruna",
                "right",
                GOLD,
            )
        elif v in ("show", "intro"):
            show = v == "show"
            i = CHAPTERS[self.chapter][-1] if show else self.index
            u.pic(self.bruno, 203, 330 + bob, 385, 448)
            u.panel(697, 336, 577, 476, MILK, 32)
            t = 0.7 if self.ctx.option("still") else min(1, (self.time % 4.5) / 3.2)
            if show:
                preview(u, i, 697, 259, 509, t)
                u.text("Nowa część w warsztacie", 696, 426, 25, BLUE)
                u.button(
                    "gallery",
                    696,
                    483,
                    308,
                    71,
                    PARTS[BONUS[self.chapter]],
                    art.icon(BONUS[self.chapter]),
                    GOLD,
                )
            else:
                wrap(u, self.task["story"], 697, 155, 524, 23)
                preview(u, i, 697, 304, 378, t)
                wrap(u, self.task["instruction"], 697, 457, 510, 23, DARK)
                u.button("begin", 697, 528, 342, 68, "Budujemy!", "play", MINT, 29)
            u.button(
                "prizes" if show else "levels",
                205,
                546,
                245,
                70,
                "Maszyny" if show else "Zadania",
                "left",
                GOLD,
            )
        elif v in ("build", "run", "turn", "win"):
            self.draw_task(u)
        elif v == "gallery":
            for j, parts in enumerate(self.saves):
                x = 187 + j * 325
                u.panel(x, 301, 309, 293)
                u.hit("lab:" + str(j), x, 301, 309, 293)
                u.text("Budowla " + str(j + 1), x, 192, 27, BLUE)
                Lab.preview(u, parts, x, 288)
                u.button(
                    "lab:" + str(j),
                    x,
                    394,
                    247,
                    68,
                    "Otwórz" if parts else "Zacznij",
                    "play",
                    MINT,
                )
                u.hit("lab:" + str(j), x, 301, 309, 293)
            u.button("hub", 172, 536, 266, 68, "Warsztat", "left")
            u.text("Twoje budowle zapisują się same.", 646, 538, 28, MILK, 645, 3)
        elif v == "lab":
            self.lab.draw(u, token_button)

    def targets(self, u):
        p = self.p
        active = self.pick
        a = self.ctx.app
        if a.press and a.press[1].startswith("take:"):
            active = a.press[1][5:]
        for key, points in p.points.items():
            token, j = self.placed.get(key, (None, None))
            if p.c == 5:
                m = p.merged(self.placed)
                rs = [radius(m.get("g" + str(i), "cog")) for i in range(p.gears)]
                i = int(key[1])
                points = [(350 - sum(rs) + sum(rs[:i]) * 2 + rs[i], 185)]
            for idx, (px, py) in enumerate(points):
                x, y = 32 + round(px), 120 + py
                match = active in p.slots[key]
                u.hit(f"put:{key}:{idx}", x, y, 70 if p.c != 5 else 64, 66)
                if j == idx and not match:
                    continue
                if token and not match and len(points) == 1:
                    continue
                if token and len(points) > 1 and j != idx and not active:
                    art.circ(u.screen, (x, y), 12, MILK, BLUE)
                    continue
                art.circ(
                    u.screen,
                    (x, y),
                    32,
                    GOLD if match else WHITE,
                    DARK if match else BLUE,
                    3,
                )
                for n in range(10):
                    pg.draw.arc(
                        u.screen,
                        DARK if match else BLUE,
                        (x - 27, y - 27, 54, 54),
                        n * 0.628,
                        n * 0.628 + 0.33,
                        2,
                    )
                if not self.hard or match:
                    u.pic(art.icon(active if match else p.slots[key][0]), x, y, 38, 38)
                else:
                    u.text("?", x, y, 31, BLUE)
        hint = p.hint(self.placed)
        if hint:
            key, t, j = hint
            if self.pick == t:
                u.hint(f"put:{key}:{j}")
            else:
                u.hint("take:" + t, f"put:{key}:{j}")
        else:
            u.hint("run")

    def draw_task(self, u):
        p = self.p
        v = self.view
        win = v == "win"
        t = 0 if self.ctx.option("still") and v == "run" else self.t
        u.panel(382, 295, 722, 372, MILK, 15)
        u.screen.blit(art.scene(p, self.placed, t, self.ok), (32, 120))
        u.panel(880, 295, 246, 371, MILK, 25)
        if v == "build":
            u.button("story", 879, 157, 212, 77, "Opowieść", self.bruno, ICE, 21)
        else:
            u.pic(self.bruno, 878, 159, 96, 98)
        text = self.task["instruction"]
        if v == "turn":
            text = "Zakręć korbą lub dotknij jej kilka razy!"
            u.hit("crank", 532, 224, 184, 184)
            pg.draw.arc(u.screen, INK, (446, 138, 172, 172), 0, math.tau, 7)
            pg.draw.arc(u.screen, GOLD, (446, 138, 172, 172), 0, self.t * math.tau, 7)
            u.hint("crank")
        elif win or v == "run" or self.info:
            text = self.info
        wrap(u, text, 880, 276, 212, 21, DARK if self.ok else "#9c3829")
        if p.c == 6:
            u.text(p.weather, 879, 366, 21, BLUE, 210)
        elif self.placed.keys() == p.slots.keys():
            effort = p.assess(self.placed)[2]
            if effort is not None:
                u.text("Siła", 804, 368, 19)
                art.slab(u.screen, 904, 368, 131, 22, WHITE)
                art.slab(
                    u.screen,
                    843 + int(60 * effort),
                    368,
                    max(5, int(120 * effort)),
                    13,
                    MINT if effort <= 0.5 else CORAL,
                    None,
                )
        u.button("levels", 880, 427, 211, 68, "Zadania", "grid", COLORS[p.c], 22)
        if v == "build":
            n = len(p.tray)
            step = min(120, 725 // n)
            for i, token in enumerate(p.tray):
                token_button(
                    u,
                    token,
                    383 + step * (i - (n - 1) / 2),
                    step - 9,
                    self.pick == token,
                )
            u.button(
                "undo",
                794,
                540,
                72,
                78,
                icon="undo",
                fill=MILK if self.history else ICE,
            )
            u.button(
                "run",
                925,
                540,
                164,
                78,
                "Start",
                "play",
                MINT if self.placed.keys() == p.slots.keys() else MILK,
                26,
            )
            self.targets(u)
            if self.ctx.app.press and self.ctx.app.hover:
                key = self.ctx.app.press[1]
                if key.startswith("take:"):
                    u.pic(
                        art.icon(key[5:]),
                        self.ctx.app.hover[0],
                        self.ctx.app.hover[1] - 45,
                        77,
                    )
        elif win:
            u.panel(511, 539, 980, 92, MILK)
            u.pic("star", 78, 540, 77)
            if self.new_prize:
                u.pic(art.icon(BONUS[p.c]), 163, 540, 78, 65)
                u.text("Nowa część • " + PARTS[BONUS[p.c]], 365, 540, 24, DARK, 302)
            else:
                u.text(
                    "Udało się!  •  " + str(len(self.done)) + " / 49",
                    312,
                    540,
                    30,
                    DARK,
                    400,
                )
            u.button("again", 651, 539, 224, 68, "Jeszcze raz", "undo")
            u.button(
                "next",
                879,
                539,
                199,
                68,
                "Dalej" if self.index < 48 else "Nagrody",
                "right",
                GOLD,
            )
            if not self.ctx.option("still"):
                for j in range(12):
                    u.pic(
                        "star",
                        58 + j * 58,
                        136 + (self.time * 62 + j * 61) % 302,
                        16 + j % 3 * 8,
                    )
        else:
            u.panel(512, 540, 609, 76, ICE)
            u.text(
                "Kręć korbą!" if v == "turn" else "Sprawdźmy, jak to działa…",
                512,
                540,
                26,
            )
