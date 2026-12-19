import logging
import math
import subprocess
from logging.handlers import RotatingFileHandler

import pygame as pg

from .data import ROOT, Store, discover, inside, load_class, unload
from .ui import BLUE, CORAL, GOLD, INK, MILK, MINT, UI, WHITE, local, rect, viewport


class Sound:
    def __init__(self, app):
        self.app = app
        self.ok = bool(pg.mixer.get_init())
        self.track = None
        self.sync()

    def sync(self):
        if not self.ok:
            return
        if not self.app.option("voice"):
            pg.mixer.Channel(1).stop()
        if not self.app.option("music"):
            pg.mixer.Channel(0).stop()
        elif not pg.mixer.Channel(0).get_busy():
            try:
                self.track = pg.mixer.Sound(str(ROOT / "assets/music.wav"))
                pg.mixer.Channel(0).play(self.track, -1)
            except (OSError, pg.error):
                logging.exception("Muzyka")

    def say(self, key):
        if not self.ok or not self.app.option("voice") or not key:
            return
        folders = [self.app.store.data / "voice"]
        if self.app.game:
            folders.append(self.app.catalog[self.app.key]["folder"] / "assets/voice")
        folders.append(ROOT / "assets/voice")
        for folder in folders:
            try:
                clip = inside(folder, key + ".wav")
                pg.mixer.Channel(1).play(pg.mixer.Sound(str(clip)))
                return
            except FileNotFoundError:
                continue
            except (ValueError, OSError, pg.error):
                logging.exception("Głos %s", key)

    def effect(self, key):
        if self.ok and self.app.option("fx"):
            try:
                pg.mixer.Channel(2).play(
                    pg.mixer.Sound(str(ROOT / "assets" / (key + ".wav")))
                )
            except (OSError, pg.error):
                logging.exception("Efekty")


class Context:
    def __init__(self, app):
        self.app = app
        self.folder = app.catalog[app.key]["folder"]

    def option(self, name):
        return self.app.option(name)

    def say(self, name):
        self.app.sound.say(name)

    def checkpoint(self):
        self.app.save()

    def complete(self, mission, final=False):
        a = self.app
        stats = a.stats()
        if str(mission) not in stats["done"]:
            stats["done"].append(str(mission))
        if final:
            a.store.decor.setdefault(a.key, [200 + len(a.store.decor) % 5 * 140, 360])
        a.sound.effect("win")
        a.save()

    def miss(self, voice="tip"):
        self.app.misses += 1
        if self.app.misses >= 2:
            self.app.help(voice)
            self.app.misses = 0

    def assist(self):
        self.app.help()

    def guide(self):
        self.app.guide_until = self.app.time + 4


class App:
    defaults = dict(music=True, voice=True, fx=True, still=False, easy=True, rest=0)

    def __init__(self, size=None):
        pg.init()
        pg.display.set_caption("Wyspa Odkrywców")
        pg.display.set_icon(pg.image.load(str(ROOT / "assets/icon.png")))
        self.full = size is None
        self.window = pg.display.set_mode(
            size or (0, 0), pg.RESIZABLE if size else pg.FULLSCREEN
        )
        self.store = Store()
        self.logger = RotatingFileHandler(
            self.store.log, maxBytes=200000, backupCount=1, encoding="utf8"
        )
        logging.getLogger().addHandler(self.logger)
        self.catalog, self.errors = discover(self.store.games)
        self.time = self.playtime = self.guide_until = self.misses = 0
        self.game = self.key = self.press = self.hover = self.selected = None
        self.tracking = None
        self.screen = "map"
        self.page = 0
        self.notice = ""
        self.running = True
        self.keys = set()
        self.ui = UI(self)
        self.sound = Sound(self)
        self.sound.say("map")
        self.elapsed = 0
        self.draw()

    def option(self, name):
        return self.store.options.get(name, self.defaults.get(name, False))

    def stats(self):
        return self.store.stats.setdefault(self.key, dict(done=[], help=0))

    def save(self):
        if self.game:
            self.store.write(self.key, self.game.save())
            self.store.profile["last"] = self.key
        self.store.commit()

    def release_game(self):
        if self.game:
            unload(self.game.__class__.__module__)
        self.game = self.key = None

    def error(self):
        logging.exception("Gra %s", self.key)
        self.release_game()
        self.go("error")

    def start(self, key, fresh=False):
        try:
            self.release_game()
            self.key = key
            cls = load_class(self.catalog[key])
            ctx = Context(self)
            if not fresh:
                self.game = self.store.read(key, lambda state: cls(ctx, state))
            if self.game is None:
                self.game = cls(ctx, None)
            self.go("game")
            self.prompt()
        except (Exception, SystemExit):
            self.error()

    def go(self, screen):
        self.screen = screen
        self.tracking = None
        self.page = 0
        self.ui.focus = self.press = self.hover = self.selected = None
        self.guide_until = self.misses = 0
        self.elapsed = 0
        self.notice = ""
        if self.sound.ok:
            pg.mixer.Channel(1).stop()
        if screen in ("map", "list", "port", "break"):
            self.sound.say(screen if screen != "port" or self.store.decor else "empty")

    def prompt(self):
        self.misses = 0
        self.elapsed = 0
        if self.guide_until <= self.time:
            self.guide_until = 0
        self.sound.say(self.game.prompt()[1])

    def help(self, voice="tip"):
        self.stats()["help"] += 1
        self.sound.say(voice)
        self.guide_until = self.time + 7

    def leave(self, screen="map"):
        self.save()
        self.release_game()
        self.go(screen)

    def back(self):
        if self.screen == "map":
            self.go("exit")
        elif self.screen == "game":
            self.save()
            self.go("pause")
        elif self.screen in ("pause", "break"):
            self.go("game")
            self.prompt()
        elif self.screen == "error":
            self.go("list")
        else:
            self.leave()

    def action(self, k, pos=None):
        try:
            self._action(k, pos)
        except (Exception, SystemExit):
            self.error()
        self.draw()

    def _action(self, k, pos):
        if not k:
            return
        self.sound.effect("pop")
        if k == "@back":
            self.back()
        elif k == "@home":
            self.leave()
        elif k == "@close":
            self.go("exit")
        elif k == "@quit":
            self.running = False
        elif k in ("@list", "@port", "@new", "@parent"):
            self.leave(k[1:])
        elif k == "@lock":
            self.notice = "Przytrzymaj przez 3 s  •  Ctrl + P"
        elif k == "@again":
            self.start(self.key, True)
        elif k.startswith("@start:"):
            self.start(k[7:].split("#")[0])
        elif k in ("@prev", "@next"):
            self.page += 1 if k == "@next" else -1
            self.ui.focus = None
        elif self.screen == "game":
            if k == "@say":
                self.sound.say(self.game.prompt()[1])
                self.guide_until = self.time + 4
            elif k == "@help":
                self.help(getattr(self.game, "tip", lambda: "tip")())
            else:
                before = self.game.prompt()
                self.game.action(k)
                if self.game and self.screen == "game" and before != self.game.prompt():
                    self.prompt()
                    self.ui.focus = None
        elif self.screen == "parent":
            if k == "refresh":
                self.catalog, self.errors = discover(self.store.games)
                self.page = 0
                self.notice = f"Gry w katalogu • {len(self.catalog)}"
            elif k in ("folder", "log"):
                try:
                    subprocess.Popen(
                        [
                            "xdg-open",
                            str(self.store.games if k == "folder" else self.store.log),
                        ]
                    )
                except OSError:
                    self.notice = "Otwórz folder ręcznie"
            elif k in self.defaults:
                self.store.options[k] = (
                    (self.option(k) + 10) % 40 if k == "rest" else not self.option(k)
                )
                self.playtime = 0
                self.sound.sync()
                self.save()
        elif self.screen == "port":
            if k.startswith("decor:"):
                self.selected = k[6:]
                self.sound.say("decorate")
            elif k == "place" and self.selected and pos:
                self.store.decor[self.selected] = [
                    max(55, min(969, pos[0])),
                    max(174, min(424, pos[1])),
                ]
                self.save()
                self.selected = None
            elif k == "done":
                self.selected = None

    def update(self, dt):
        self.time += dt
        self.elapsed += dt
        if self.press and self.press[1] == "@lock" and self.time - self.press[3] >= 3:
            self.go("parent")
        if self.screen == "game":
            self.playtime += dt
            if self.option("rest") and self.playtime >= self.option("rest") * 60:
                self.playtime = 0
                self.action("@back")
                if self.screen == "pause":
                    self.go("break")
                return
            try:
                before = self.game.prompt()
                self.game.update(dt)
                if self.game.prompt() != before:
                    self.prompt()
            except (Exception, SystemExit):
                self.error()

    def event(self, e):
        if e.type == pg.QUIT:
            self.running = False
        elif e.type == pg.WINDOWFOCUSLOST:
            self.press = self.hover = None
            self.keys.clear()
            if self.screen == "game":
                self.action("@back")
        elif e.type == pg.KEYUP:
            self.keys.discard(e.key)
        elif (
            e.type == pg.KEYDOWN
            and e.key not in self.keys
            and not getattr(e, "repeat", False)
        ):
            self.keys.add(e.key)
            self.keyboard(e)
        elif e.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP, pg.MOUSEMOTION):
            if getattr(e, "touch", False) or getattr(e, "button", 1) != 1:
                return
            self.pointer("mouse", e.type, e.pos)
        elif e.type in (pg.FINGERDOWN, pg.FINGERMOTION, pg.FINGERUP):
            w, h = self.window.get_size()
            self.pointer(
                (e.touch_id, e.finger_id), e.type, (int(e.x * w), int(e.y * h))
            )

    def pointer(self, ident, event, xy):
        pos = local(viewport(self.window.get_size()), xy)
        k = self.ui.at(pos)
        if event in (pg.MOUSEBUTTONDOWN, pg.FINGERDOWN):
            if not self.press and k:
                self.press = (ident, k, pos, self.time)
                self.hover = pos
                self.tracking = None
                self.ui.focus = None
            return
        if not self.press or self.press[0] != ident:
            return
        _, first, start, _ = self.press
        self.hover = pos
        if event in (pg.MOUSEMOTION, pg.FINGERMOTION):
            if (
                self.screen == "game"
                and hasattr(self.game, "track")
                and k
                and not k.startswith("@")
                and not first.startswith("@")
                and k != self.tracking
                and (self.tracking or k != first)
            ):
                try:
                    if self.game.track(first, k):
                        self.tracking = k
                except (Exception, SystemExit):
                    self.error()
            if first == "@lock" and first != k:
                self.press = None
            return
        self.press = None
        if not pos or (self.tracking and k == self.tracking):
            return
        if k == first:
            self.action(k, pos)
        elif first.startswith("decor:") and k == "place":
            self.selected = first[6:]
            self.action(k, pos)
        elif (
            self.screen == "game"
            and not first.startswith("@")
            and k
            and not k.startswith("@")
            and hasattr(self.game, "drag")
        ):
            try:
                before = self.game.prompt()
                self.game.drag(first, k)
                if before != self.game.prompt():
                    self.prompt()
            except (Exception, SystemExit):
                self.error()
            self.draw()

    def keyboard(self, e):
        ui = self.ui
        if e.key == pg.K_F11:
            self.full = not self.full
            self.press = None
            self.window = pg.display.set_mode(
                (0, 0) if self.full else (980, 575),
                pg.FULLSCREEN if self.full else pg.RESIZABLE,
            )
        elif e.key == pg.K_ESCAPE:
            self.action("@back")
        elif e.key == pg.K_p and e.mod & pg.KMOD_CTRL:
            self.action("@parent")
        elif e.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE):
            if ui.focus in ui.buttons:
                self.action(ui.focus)
            else:
                ui.focus = next(iter(ui.buttons), None)
        elif e.key == pg.K_TAB and ui.buttons:
            order = list(ui.buttons)
            i = order.index(ui.focus) if ui.focus in order else -1
            ui.focus = order[(i + (-1 if e.mod & pg.KMOD_SHIFT else 1)) % len(order)]
        elif e.key in (pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT):
            dx, dy = {
                pg.K_UP: (0, -1),
                pg.K_DOWN: (0, 1),
                pg.K_LEFT: (-1, 0),
                pg.K_RIGHT: (1, 0),
            }[e.key]
            if self.screen == "port" and self.selected:
                x, y = self.store.decor[self.selected]
                self.store.decor[self.selected] = [
                    min(969, max(55, x + dx * 18)),
                    min(424, max(174, y + dy * 18)),
                ]
                ui.focus = "done"
                self.store.commit()
            elif (
                self.screen == "game"
                and ui.focus is None
                and hasattr(self.game, "direction")
            ):
                try:
                    if not self.game.direction(dx, dy):
                        ui.focus = next(iter(ui.buttons), None)
                except (Exception, SystemExit):
                    self.error()
            else:
                self.ui.focus_move(dx, dy)

    def draw(self):
        u = self.ui
        u.begin()
        show = False
        if self.screen == "map":
            self.map(u)
        elif self.screen in ("list", "new"):
            self.listing(u)
        elif self.screen == "port":
            self.port(u)
        elif self.screen == "parent":
            self.parent(u)
        elif self.screen == "game":
            try:
                self.game.draw(u)
                title, _, stage = self.game.prompt()
                u.panel(512, 47, 622, 66, MILK, 26)
                u.text(title, 474, 47, 27, width=505)
                for i in range(3):
                    pg.draw.circle(u.screen, INK, (745 + i * 26, 47), 11)
                    pg.draw.circle(
                        u.screen, GOLD if i < stage else WHITE, (745 + i * 26, 47), 8
                    )
                for k, icon, x in [
                    ("@home", "home", 48),
                    ("@back", "pause", 130),
                    ("@say", "sound", 894),
                    ("@help", None, 976),
                ]:
                    u.button(
                        k,
                        x,
                        47,
                        68,
                        68,
                        "" if icon else "?",
                        icon,
                        GOLD if not icon else MILK,
                        38,
                    )
                show = (
                    self.time < self.guide_until
                    or (stage == 1 and self.elapsed < 5)
                    or (stage == 2 and 6 < self.elapsed < 11)
                )
            except (Exception, SystemExit):
                self.error()
                return self.draw()
        else:
            self.overlay(u)
        u.finish(show)
        if self.press and self.press[1] in u.buttons:
            target = self.press[1]
            u.ring(target, MINT)
            if target == "@lock":
                pg.draw.arc(
                    u.screen,
                    CORAL,
                    u.buttons[target].inflate(6, 6),
                    0.0,
                    math.tau * (self.time - self.press[3]) / 3,
                    7,
                )
            elif self.hover and math.dist(self.hover, self.press[2]) > 12:
                u.pic("hand", *self.hover, 58)
        if self.screen == "map" and (self.notice or self.store.warning):
            u.panel(512, 118, 410, 40, GOLD, 16)
            u.text(self.notice or self.store.warning, 512, 118, 20, width=392)

    def map(self, u):
        u.bg("map")
        u.text("Wyspa Odkrywców", 502, 51, 53, MILK, 526, 5)
        u.button("@list", 112, 49, 196, 68, "Wszystkie gry", "grid", MILK, 21)
        u.button("@lock", 891, 49, 68, 68, icon="lock")
        u.button("@close", 975, 49, 68, 68, icon="close")
        for key, x, y, w, h, base in [
            ("targ", 215, 208, 235, 194, 336),
            ("latarnia", 816, 166, 200, 193, 296),
            ("poczta", 509, 278, 215, 193, 403),
        ]:
            if key not in self.catalog:
                continue
            info = self.catalog[key]
            if key == "poczta":
                pg.draw.ellipse(u.screen, "#b7fff1", rect(x, y + 84, 228, 27))
            u.pic(info["image"], x, y + math.sin(u.t * 2 + x) * 4, w, h)
            u.panel(x, base, 242, 48, MILK, 24)
            u.text(info["title"], x, base, 24, width=217)
            u.hit(
                "@start:" + key,
                x,
                (y - h // 2 + base + 26) // 2,
                248,
                base + 26 - y + h // 2,
            )
            if key in self.store.decor:
                u.pic("star", x - 117, base, 50)
        u.pic("dock", 857, 438, 225)
        u.panel(849, 511, 220, 53, GOLD, 24)
        u.text("Mój port", 849, 511, 26)
        u.hit("@port", 849, 464, 232, 152)
        if self.extra():
            u.pic("star", 947, 489, 48)
        u.pic("otter", 87, 515 + math.sin(3 * u.t) * 3, 169)
        u.panel(285, 512, 230, 83, MILK)
        u.text("Cześć! Tu Tosia.", 285, 495, 22)
        u.text("Wybierz miejsce!", 285, 527, 22, BLUE)
        # Top-level controls take precedence over the island under their edge.
        for hot in ("@lock", "@list", "@close"):
            u.buttons[hot] = u.buttons.pop(hot)
        last = self.store.profile.get("last")
        if last in self.catalog:
            u.button(
                "@start:" + last + "#last",
                562,
                524,
                225,
                78,
                "Graj dalej",
                "play",
                MINT,
                26,
            )

    def extra(self):
        return [k for k in self.catalog if k not in ("targ", "poczta", "latarnia")]

    def pages(self, u, count, n, y=544):
        total = max(1, (count + n - 1) // n)
        self.page = min(self.page, total - 1)
        if self.page:
            u.button("@prev", 403, y, icon="left")
        if self.page < total - 1:
            u.button("@next", 621, y, icon="right")
        if total > 1:
            u.text(f"{self.page + 1} / {total}", 512, y, 25, MILK, 100, 3)
        return self.page * n

    def heading(self, u, label):
        u.bg("sea")
        u.button("@home", 51, 49, icon="home")
        u.text(label, 512, 49, 42, MILK, 740, 4)

    def listing(self, u):
        self.heading(u, "Wszystkie gry" if self.screen == "list" else "Nowe przygody")
        keys = list(self.catalog) if self.screen == "list" else self.extra()
        offset = self.pages(u, len(keys), 6, 550)
        for i, k in enumerate(keys[offset : offset + 6]):
            x = 203 + i % 3 * 309
            y = 197 + i // 3 * 201
            m = self.catalog[k]
            u.panel(x, y, 285, 182)
            u.hit("@start:" + k, x, y, 285, 182)
            u.pic(m["image"], x, y - 18, 145, 124)
            u.text(m["title"], x, y + 61, 24, width=260)
            if k in self.store.decor:
                u.pic("star", x + 98, y - 52, 48)
        if self.errors:
            u.panel(512, 495, 610, 35, GOLD, 14)
            u.text("Pominięte gry • " + self.errors[0], 512, 495, 18, width=584)

    def port(self, u):
        self.heading(u, "Mój port")
        u.hit("place", 512, 293, 998, 350)
        u.pic("dock", 173, 190, 268)
        u.pic("boat", 839, 226 + math.sin(u.t * 2) * 4, 200)
        for k, pos in self.store.decor.items():
            if k in self.catalog:
                u.pic(self.catalog[k]["image"], *pos, 98)
        keys = [k for k in self.store.decor if k in self.catalog]
        if keys:
            start = self.pages(u, len(keys), 4, 112)
            for i, k in enumerate(keys[start : start + 4]):
                u.button(
                    "decor:" + k,
                    89 + 106 * i,
                    536,
                    94,
                    92,
                    icon=self.catalog[k]["image"],
                    fill=GOLD if self.selected == k else MILK,
                )
            if self.selected:
                u.button("done", 514, 536, icon="check", fill=MINT)
            u.text("Wybierz ozdobę i ustaw ją na wodzie", 512, 455, 24, MILK, 650, 3)
        else:
            u.pic("otter", 510, 269, 175)
            u.panel(512, 391, 591, 72)
            u.text("Za każdą przygodę dostaniesz ozdobę!", 512, 391, 26)
        u.button("@list", 682, 536, 228, 72, "Wszystkie gry", "grid")
        if self.extra():
            u.button("@new", 910, 536, 200, 72, "Nowe przygody", "star", GOLD)

    def parent(self, u):
        self.heading(u, "Dla rodzica")
        u.button("log", 932, 46, 142, 65, "Dziennik")
        for i, (k, title) in enumerate(
            [
                ("music", "Muzyka"),
                ("fx", "Efekty"),
                ("voice", "Głos"),
                ("still", "Mało ruchu"),
                ("easy", "Poziom"),
                ("rest", "Przerwa"),
            ]
        ):
            x = 104 + 163 * i
            value = self.option(k)
            label = (
                ("Łatwy" if value else "Zwykły")
                if k == "easy"
                else (str(value) + " min" if value else "Wył.")
                if k == "rest"
                else ("Wł." if value else "Wył.")
            )
            u.panel(x, 132, 151, 76, MINT if value else MILK)
            u.hit(k, x, 132, 151, 76)
            u.text(title, x, 115, 19)
            u.text(label, x, 146, 23)
        u.panel(512, 285, 978, 193)
        keys = list(self.catalog)
        start = self.pages(u, len(keys), 3, 535)
        for i, k in enumerate(keys[start : start + 3]):
            y = 221 + i * 59
            values = self.store.stats.get(k, {"done": [], "help": 0})
            u.text(self.catalog[k]["title"], 171, y, 22, width=266)
            u.text("Misje • " + str(len(values["done"])), 383, y, 20)
            u.text("Podpowiedzi • " + str(values["help"]), 577, y, 19)
            u.text(", ".join(self.catalog[k]["skills"]), 824, y, 19, BLUE, 301)
        u.text(str(self.store.games), 512, 413, 19, MILK, 958, 2)
        u.text(
            self.notice
            or self.store.warning
            or (self.errors[0] if self.errors else "Kopiuj tu tylko zaufane gry."),
            512,
            456,
            21,
            MILK,
            950,
            2,
        )
        u.button("folder", 182, 535, 302, 70, "Otwórz folder")
        u.button("refresh", 843, 535, 302, 70, "Odśwież katalog", fill=GOLD)

    def overlay(self, u):
        u.bg("night")
        u.pic("otter", 512, 162, 200)
        u.panel(512, 342, 675, 222)
        title = {
            "pause": "Pauza",
            "break": "Chwila na odpoczynek?",
            "error": "Nie udało się otworzyć gry",
            "exit": "Kończymy zabawę?",
        }[self.screen]
        u.text(title, 512, 284, 34)
        if self.screen == "error":
            u.text("Szczegóły znajdziesz w dzienniku rodzica.", 512, 335, 22)
            u.button("@list", 512, 396, 270, 66, "Wszystkie gry", "grid")
        elif self.screen == "exit":
            u.button("@home", 372, 379, 241, 74, "Zostań", "home", MINT)
            u.button("@quit", 651, 379, 241, 74, "Zakończ", "close", CORAL)
        else:
            u.button("@back", 372, 379, 241, 74, "Graj dalej", "play", MINT)
            u.button("@home", 651, 379, 241, 74, "Mapa", "home")

    def render(self):
        self.draw()
        view = viewport(self.window.get_size())
        self.window.fill("#101c30")
        self.window.blit(pg.transform.scale(self.ui.screen, view.size), view)
        pg.display.flip()

    def close(self):
        try:
            self.save()
        except (Exception, SystemExit):
            logging.exception("Zamykanie")
        self.release_game()
        logging.getLogger().removeHandler(self.logger)
        self.logger.close()

    def run(self):
        clock = pg.time.Clock()
        try:
            while self.running:
                dt = min(0.12, clock.tick(30) / 1000)
                for e in pg.event.get():
                    self.event(e)
                self.update(dt)
                self.render()
        finally:
            self.close()
            pg.quit()
