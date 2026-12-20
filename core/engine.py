import logging
import math
import os
import subprocess
from logging.handlers import RotatingFileHandler

import pygame as pg

from . import adventure, report, updates
from .data import ROOT, Store, TrialStore, discover, load_class, unload
from .sound import LEVELS, Sound
from .ui import BLUE, CORAL, GOLD, INK, MILK, MINT, UI, WHITE, local, rect, viewport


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
        if (
            a.key in adventure.TOTAL
            and int(mission if a.key != "poczta" else a.game.level + 1)
            < adventure.TOTAL[a.key]
        ):
            a.advance_at = a.time + 4
        a.sound.effect("win")
        a.save()

    def result(self, correct, detail=""):
        report.note(self.app, correct, detail)
        if correct:
            self.app.progress()

    def miss(self, voice="tip", detail=""):
        self.result(False, detail)
        self.app.misses += 1

    def assist(self):
        self.app.misses += 1

    def guide(self):
        self.app.misses += 1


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
        self.updater = updates.Panel()
        self.journal = report.Journal()
        self.restart = False
        self.player = Store()
        self.store = self.player
        self.player_time = 0
        self.logger = RotatingFileHandler(
            self.store.log, maxBytes=200000, backupCount=1, encoding="utf8"
        )
        logging.getLogger().addHandler(self.logger)
        self.catalog, self.errors = discover(self.store.games)
        self.time = self.playtime = self.guide_until = self.misses = 0
        self.game = self.key = self.press = self.hover = self.selected = None
        self.tracking = None
        self.advance_at = None
        self.volume_return = "parent"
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

    @property
    def testing(self):
        return self.store is not self.player

    def begin_trial(self, copy_progress):
        # Enter only from the parent panel, after any active game was saved
        # and released. A running game can never change save destinations.
        if self.screen != "trial" or self.testing or self.game is not None:
            return
        self.store = TrialStore(self.player, self.catalog, copy_progress)
        self.player_time, self.playtime = self.playtime, 0
        self.go("map")
        self.notice = "Kopia postępów" if copy_progress else "Test od początku"

    def end_trial(self):
        if not self.testing:
            return
        self.release_game()
        self.store = self.player
        self.playtime = self.player_time
        self.go("parent")
        self.sound.sync()
        self.notice = "Test zakończony. Postępy dziecka są bez zmian."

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
            if key in adventure.STORIES and not self.option(
                "intro12" if key == "latarnia" else "intro_" + key
            ):
                self.go("intro")
                self.sound.say("circuit" if key == "latarnia" else "intro-" + key)
            else:
                self.go("game")
                self.prompt()
        except (Exception, SystemExit):
            self.error()

    def go(self, screen):
        self.advance_at = None
        self.progress()
        self.screen = screen
        self.tracking = None
        self.page = 0
        self.ui.focus = self.press = self.hover = self.selected = None
        self.guide_until = self.misses = 0
        self.elapsed = 0
        self.notice = ""
        self.sound.stop_voice()
        if screen == "map":
            self.sound.say("back")
        elif screen in ("list", "port", "break"):
            self.sound.say(screen if screen != "port" or self.store.decor else "empty")

    def progress(self):
        self.elapsed = self.misses = self.guide_until = 0
        self.hint_stage = 0

    def prompt(self, previous=None):
        voice = self.game.prompt()[1]
        if (
            previous
            and self.key == "latarnia"
            and voice in ("turn", "wire", "switch")
            and self.game.level % 3
        ):
            self.progress()
            self.sound.stop_voice()
            return
        if (
            previous
            and self.key == "targ"
            and (
                voice == "place"
                or previous[1] == "place"
                and voice not in ("ready", "ready-2", "ready-3")
            )
        ):
            self.sound.pending = None
            return
        if previous and previous[1] == voice and self.key != "english":
            return
        self.progress()
        if (
            self.key == "poczta"
            and self.game.reading.view == "word"
            and previous
            and previous[1] == "syl-wybor"
        ):
            self.sound.say("syl-luka" if self.game.reading.gap else "syl-cale")
            self.sound.say(voice, 0.2)
        elif (
            self.key == "english"
            and self.game.view in ("learn", "quiz")
            and previous
            and previous[1] in ("atlas-mapa", "wybor-jezyka")
        ):
            self.sound.say("atlas-karty")
            self.sound.say(voice, 0.3)
        elif (
            self.key == "english"
            and self.game.view == "quiz"
            and previous
            and previous[2] == 1
        ):
            self.sound.say("atlas-quiz")
            self.sound.say(voice, 0.2)
        elif (
            self.key == "english"
            and self.game.view == "classic"
            and not self.game.echo
            and self.game.i in (0, 33, 85)
        ):
            self.sound.say({0: "listen", 33: "letters", 85: "phrase"}[self.game.i])
            self.sound.say(voice, 0.2)
        elif (
            self.key == "english"
            and self.game.view == "classic"
            and self.game.echo
            and self.game.i == 0
        ):
            self.sound.say("echo")
            self.sound.say(voice, 0.2)
        else:
            self.sound.say(voice)

    def help(self, voice="tip"):
        report.note(self, "help")
        self.hint_stage = 2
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
        elif self.screen == "audio":
            self.go(self.volume_return)
        elif self.screen in ("trial", "updates", "pin", "journal"):
            self.go("parent")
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
        if (
            self.screen == "updates"
            and self.updater.state in ("ready", "installing")
            and k != "restart"
        ):
            return
        if not k:
            return
        if self.screen != "audio":
            self.sound.effect("pop")
        if k == "@end-trial" and self.testing:
            self.end_trial()
        elif k == "@back":
            self.back()
        elif k == "@home":
            self.leave()
        elif k == "@volume" and self.screen in ("map", "pause", "break"):
            self.volume_return = self.screen
            self.go("audio")
        elif k == "@close":
            self.go("exit")
        elif k == "@quit":
            self.running = False
        elif k in ("@list", "@port", "@new", "@parent"):
            self.leave(k[1:])
        elif k == "@lock":
            self.notice = "Przytrzymaj przez 3 s  •  Ctrl + P"
        elif k == "@story" and self.screen == "map":
            if self.sound.speaking("story"):
                self.sound.stop_voice()
            else:
                self.sound.say("story")
        elif k == "@again":
            # Restart the main route without discarding optional lessons.
            if hasattr(self.game, "restart_story"):
                self.game.restart_story()
                self.save()
                self.go("game")
                self.prompt()
            else:
                self.start(self.key, True)
        elif k.startswith("@start:"):
            key, _, target = k[7:].partition("#")
            if self.game:
                self.save()
            self.start(key)
            if (
                self.screen == "game"
                and target in ("prizes", "last")
                and hasattr(self.game, "open_at")
            ):
                before = self.game.prompt()
                self.game.open_at(target)
                self.prompt(before)
        elif k in ("@prev", "@next"):
            self.page += 1 if k == "@next" else -1
            self.ui.focus = None
        elif self.screen == "game":
            if k == "@say":
                self.sound.say(
                    self.game.prompt()[1] or ("paint" if self.key == "paint" else None)
                )
            elif k == "@help":
                self.help(getattr(self.game, "tip", lambda: "tip")())
            else:
                if k == "next":
                    self.advance_at = None
                before = self.game.prompt()
                self.game.action(k)
                if self.game and self.screen == "game" and before != self.game.prompt():
                    self.prompt(before)
                    self.ui.focus = None
        elif self.screen in ("pin", "journal"):
            self.journal.action(self, k)
        elif self.screen == "intro":
            if k == "begin":
                self.store.options[
                    "intro12" if self.key == "latarnia" else "intro_" + self.key
                ] = True
                self.store.commit()
                self.go("game")
                self.prompt()
            elif k == "repeat":
                self.sound.say(
                    "circuit" if self.key == "latarnia" else "intro-" + self.key
                )
        elif self.screen == "updates":
            if k in ("install", "check"):
                self.updater.work(k)
            elif k == "restart" and self.updater.state == "ready":
                self.running = False
                self.restart = True
        elif self.screen == "trial":
            if k in ("trial-new", "trial-copy"):
                self.begin_trial(k == "trial-copy")
        elif self.screen == "audio":
            self.audio_action(k, pos)
        elif self.screen == "parent":
            if k == "report" and not self.testing:
                self.journal.pin = self.journal.first = self.journal.notice = ""
                self.go("pin")
            elif k == "trial" and not self.testing:
                self.go("trial")
            elif k == "updates" and not self.testing:
                self.go("updates")
                self.updater.work("check")
            elif k == "audio":
                self.volume_return = "parent"
                self.go("audio")
            elif k == "refresh":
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
            elif k in ("rest", "easy", "still"):
                self.store.options[k] = (
                    (self.option(k) + 10) % 40 if k == "rest" else not self.option(k)
                )
                if k == "rest":
                    self.playtime = 0
                self.save()
        elif self.screen == "port":
            if k.startswith("decor:"):
                self.selected = k[6:]
                self.sound.say("decorate")
            elif k == "place" and self.selected and pos:
                self.store.decor[self.selected] = [
                    max(55, min(969, pos[0])),
                    max(264, min(393, pos[1])),
                ]
                self.save()
                self.selected = None
            elif k == "done":
                self.selected = None

    def update(self, dt):
        self.time += dt
        self.elapsed += dt
        self.sound.update(dt)
        if self.screen == "journal" and self.time >= self.journal.until:
            self.go("parent")
        if (
            self.screen == "game"
            and self.ui.cues
            and self.ui.cues[0] not in ("next", "@port")
        ):
            if not self.hint_stage and (self.elapsed >= 12 or self.misses >= 3):
                self.hint_stage = 1
                self.guide_until = self.time + 6
                self.stats()["help"] += 1
                report.note(self, "help")
            elif (
                self.hint_stage == 1
                and self.time >= self.guide_until
                and not self.sound.speaking()
            ):
                self.hint_stage = 2
                self.guide_until = self.time + 4
                self.sound.say(
                    getattr(self.game, "tip", lambda: self.game.prompt()[1])()
                )

        if self.press and self.press[1] == "@lock" and self.time - self.press[3] >= 3:
            self.go("parent")
        if self.screen == "game":
            if (
                self.advance_at
                and self.time >= self.advance_at
                and not self.sound.speaking()
                and not self.press
                and "next" in self.ui.buttons
            ):
                self.action("next")
                return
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
                    self.prompt(before)
            except (Exception, SystemExit):
                self.error()

    def event(self, e):
        if e.type == pg.QUIT:
            self.running = False
        elif e.type == pg.WINDOWFOCUSLOST:
            if self.screen in ("pin", "journal"):
                self.go("parent")
            if self.screen == "audio":
                self.store.commit()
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

    def gesture(self, key, pos, phase):
        if self.screen != "game" or key not in getattr(self.game, "pointer_keys", ()):
            return False
        try:
            before = self.game.prompt()
            self.game.gesture(key, pos, phase)
            if before != self.game.prompt():
                self.prompt(before)
        except (Exception, SystemExit):
            self.error()
        return True

    def pointer(self, ident, event, xy):
        pos = local(viewport(self.window.get_size()), xy)
        k = self.ui.at(pos)
        if event in (pg.MOUSEBUTTONDOWN, pg.FINGERDOWN):
            if not self.press and k:
                self.press = (ident, k, pos, self.time)
                self.hover = pos
                self.tracking = None
                self.ui.focus = None
                if self.gesture(k, pos, "start"):
                    return
                if k == "canvas" and self.key == "paint":
                    self.game.point(pos, "start")
                if self.screen == "audio" and k.startswith("slider:"):
                    self.slide(k, pos[0])
            return
        if not self.press or self.press[0] != ident:
            return
        _, first, start, _ = self.press
        self.hover = pos
        end = event in (pg.MOUSEBUTTONUP, pg.FINGERUP)
        if self.gesture(first, pos or start, "end" if end else "move"):
            if end:
                self.press = None
                self.draw()
            return
        if first == "canvas" and self.key == "paint":
            end = event in (pg.MOUSEBUTTONUP, pg.FINGERUP)
            self.game.point(pos or start, "end" if end else "move")
            if end:
                self.press = None
            return
        if self.screen == "audio" and first.startswith("slider:"):
            if pos:
                self.slide(first, pos[0])
            if event in (pg.MOUSEBUTTONUP, pg.FINGERUP):
                self.press = None
                self.finish_volume(first.split(":")[1])
                self.draw()
            return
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
                    self.prompt(before)
            except (Exception, SystemExit):
                self.error()
            self.draw()

    def keyboard(self, e):
        ui = self.ui
        if self.screen == "pin" and (
            pg.K_0 <= e.key <= pg.K_9 or e.key in (pg.K_RETURN, pg.K_BACKSPACE)
        ):
            self.action(
                "enter"
                if e.key == pg.K_RETURN
                else "erase"
                if e.key == pg.K_BACKSPACE
                else chr(e.key)
            )
        elif e.key == pg.K_F11:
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
            if self.screen == "game" and (
                (self.key == "paint" and ui.focus == "canvas")
                or (ui.focus and ui.focus == getattr(self.game, "cursor_key", None))
            ):
                self.game.direction(dx, dy)
            elif (
                self.screen == "audio" and dx and (ui.focus or "").startswith("slider:")
            ):
                self.action(("plus:" if dx > 0 else "minus:") + ui.focus.split(":")[1])
            elif self.screen == "port" and self.selected:
                x, y = self.store.decor[self.selected]
                self.store.decor[self.selected] = [
                    min(969, max(55, x + dx * 18)),
                    min(393, max(264, y + dy * 18)),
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
            adventure.port(self, u)
        elif self.screen in ("pin", "journal"):
            self.journal.draw(self, u)
        elif self.screen == "intro":
            adventure.intro(self, u)
        elif self.screen == "updates":
            self.updater.draw(u)
        elif self.screen == "parent":
            self.parent(u)
        elif self.screen == "audio":
            self.audio_panel(u)
        elif self.screen == "trial":
            self.trial_panel(u)
        elif self.screen == "game":
            try:
                self.game.draw(u)
                title, _, stage = self.game.prompt()
                u.panel(512, 47, 622, 66, MILK, 26)
                if self.key == "paint" and self.game.view == "art":
                    self.game.header(u)
                else:
                    u.text(title, 474, 47, 27, width=505)
                show_level = self.key in adventure.TOTAL and not (
                    self.key == "poczta" and self.game.reading.view
                )
                if show_level and not self.testing:
                    level = (
                        self.game.order + 1
                        if self.key == "targ"
                        else self.game.level + 1
                    )
                    u.text(f"{level} / {len(self.game.levels)}", 771, 30, 19, BLUE)
                marker_y = 61 if self.testing or show_level else 47
                if self.testing:
                    u.text("TEST", 771, 31, 20, "#993119")
                for i in range(0 if self.key == "paint" else 3):
                    pg.draw.circle(u.screen, INK, (745 + i * 26, marker_y), 11)
                    pg.draw.circle(
                        u.screen,
                        GOLD if i < stage else WHITE,
                        (745 + i * 26, marker_y),
                        8,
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
                show = self.time < self.guide_until
            except (Exception, SystemExit):
                self.error()
                return self.draw()
        else:
            self.overlay(u)
        u.finish(show)
        if self.testing:
            pg.draw.rect(u.screen, CORAL, u.screen.get_rect(), 5)
            if self.screen not in ("game", "map", "parent", "audio", "intro"):
                u.panel(925, 48, 147, 51, CORAL, 17)
                u.text("TEST", 925, 48, 23)
        if (
            self.press
            and self.press[1] in u.buttons
            and not self.press[1].startswith("slider:")
        ):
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
        if self.testing:
            u.text("Test rodzica", 406, 50, 49, CORAL, 352, 4)
            u.button("@end-trial", 698, 49, 204, 68, "Zakończ test", fill=CORAL)
        else:
            u.text("Wyspa Odkrywców", 488, 51, 51, MILK, 507, 5)
            u.button("@volume", 808, 49, 68, 68, icon="sound", fill=MINT)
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
        if not (self.notice or self.store.warning):
            for key, info in self.catalog.items():
                if info["builtin"] and info.get("on_map") is True:
                    u.button(
                        "@start:" + key,
                        505,
                        135,
                        267,
                        75,
                        info["title"],
                        info["image"],
                        GOLD,
                        24,
                    )
                    break
        u.pic("dock", 857, 438, 225)
        u.panel(849, 511, 220, 53, GOLD, 24)
        u.text("Mój port", 849, 511, 26)
        u.hit("@port", 849, 464, 232, 152)
        if self.extra():
            u.pic("star", 947, 489, 48)
        u.pic("otter", 87, 515 + math.sin(3 * u.t) * 3, 169)
        if self.sound.ok and self.sound.level("voice"):
            playing = self.sound.speaking("story")
            u.text("Wybierz miejsce!", 287, 471, 23, MILK, 239, 3)
            u.button(
                "@story",
                287,
                528,
                229,
                68,
                "Zatrzymaj" if playing else "Bajka Tosi",
                "close" if playing else "sound",
                CORAL if playing else MILK,
            )
            # A tap on Tosia herself works too.
            u.hit("@story", 205, 516, 394, 129)
        else:
            u.panel(285, 512, 230, 83, MILK)
            u.text("Cześć! Tu Tosia.", 285, 495, 22)
            u.text("Wybierz miejsce!", 285, 527, 22, BLUE)
        # Top-level controls take precedence over the island under their edge.
        for hot in ("@volume", "@lock", "@list", "@close", "@end-trial"):
            if hot in u.buttons:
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
        cols = 4 if len(keys) > 6 else 3
        offset = self.pages(u, len(keys), cols * 2, 550)
        width = 232 if cols == 4 else 285
        for i, k in enumerate(keys[offset : offset + cols * 2]):
            x = 512 + (i % cols - (cols - 1) / 2) * (width + 19)
            y = 197 + i // cols * 201
            m = self.catalog[k]
            u.panel(x, y, width, 182)
            u.hit("@start:" + k, x, y, width, 182)
            u.pic(m["image"], x, y - 18, 145, 124)
            u.text(m["title"], x, y + 61, 24, width=width - 18)
            if k in self.store.decor:
                u.pic("star", x + 98, y - 52, 48)
        if self.errors:
            u.panel(512, 495, 610, 35, GOLD, 14)
            u.text("Pominięte gry • " + self.errors[0], 512, 495, 18, width=584)

    def trial_panel(self, u):
        u.bg("sea")
        u.button("@back", 108, 49, 175, 68, "Wróć", "left")
        u.text("Test rodzica", 512, 49, 42, MILK, 602, 4)
        u.panel(512, 174, 908, 137)
        u.pic("otter", 153, 175, 152)
        u.text("Postępy dziecka są bezpieczne", 590, 150, 32, INK, 690)
        u.text("Test ma własne misje, podpowiedzi i nagrody.", 590, 201, 22, BLUE, 675)
        for key, x, icon, title, desc, fill in [
            ("trial-new", 280, "boat", "Od początku", "Zacznij z pustym portem", GOLD),
            (
                "trial-copy",
                744,
                "dock",
                "Kopia postępów",
                "Kontynuuj w miejscu dziecka",
                MINT,
            ),
        ]:
            u.panel(x, 380, 442, 218)
            u.pic(icon, x, 325, 128, 94)
            u.text(desc, x, 387, 21, BLUE, 402)
            u.button(key, x, 444, 352, 65, title, "play", fill, 25)
            # Make the whole illustrated tile respond like the labelled button.
            u.hit(key, x, 380, 442, 218)
        u.text(
            "Po zakończeniu testu lub zamknięciu gry zmiany z testu znikną.",
            512,
            546,
            23,
            MILK,
            956,
            3,
        )

    def slide(self, key, x):
        area = self.ui.buttons[key]
        fraction = (x - area.left - 20) / (area.width - 40)
        self.sound.set_level(key.split(":")[1], round(100 * fraction))

    def finish_volume(self, key):
        self.store.commit()
        if key == "fx":
            self.sound.effect("pop")

    def audio_action(self, action, pos):
        if action == "sample":
            if self.sound.speaking():
                self.sound.stop_voice()
            elif self.sound.level("voice"):
                self.sound.say("preview")
            return
        op, _, key = action.partition(":")
        if key not in LEVELS:
            return
        if op == "toggle" or (op == "slider" and not pos):
            self.sound.toggle(key)
        elif op == "slider":
            self.slide(action, pos[0])
        elif op in ("plus", "minus"):
            self.sound.set_level(
                key, self.sound.level(key) + (5 if op == "plus" else -5)
            )
        self.finish_volume(key)

    def audio_panel(self, u):
        u.bg("sea")
        u.button("@back", 108, 49, 175, 68, "Wróć", "left")
        title = "Głośność w teście" if self.testing else "Głośność"
        u.text(title, 512, 49, 42, MILK, 608, 4)
        for i, (key, title) in enumerate(
            [("voice", "Głos"), ("music", "Muzyka"), ("fx", "Efekty")]
        ):
            y = 151 + i * 113
            value = self.sound.level(key)
            u.panel(512, y, 965, 98)
            u.text(title, 123, y - 17, 25, width=151)
            u.text(f"{value}%", 123, y + 17, 23, BLUE)
            u.button("minus:" + key, 247, y, 66, 66, "−", size=36)
            u.hit("slider:" + key, 512, y, 435, 70)
            track = u.buttons["slider:" + key].inflate(-40, 0)
            end = track.left + round(track.width * value / 100)
            pg.draw.rect(
                u.screen, INK, rect(512, y, track.width + 16, 22), border_radius=11
            )
            pg.draw.rect(
                u.screen, "#c9dddf", rect(512, y, track.width + 10, 16), border_radius=8
            )
            if value:
                pg.draw.rect(
                    u.screen,
                    "#239883",
                    (track.left - 5, y - 8, end - track.left + 10, 16),
                    border_radius=8,
                )
            pg.draw.circle(u.screen, INK, (end, y), 21)
            pg.draw.circle(u.screen, GOLD if value else WHITE, (end, y), 17)
            u.button("plus:" + key, 777, y, 66, 66, "+", size=36)
            u.button(
                "toggle:" + key,
                902,
                y,
                155,
                66,
                "Wycisz" if value else "Włącz",
                fill=WHITE if value else MINT,
            )
        if not self.sound.ok:
            u.text(
                "Brak urządzenia audio. Możesz zapisać ustawienia.",
                512,
                507,
                25,
                MILK,
                948,
                3,
            )
        elif not self.sound.level("voice"):
            u.text("Włącz głos Tosi, aby posłuchać próbki.", 512, 507, 25, MILK, 948, 3)
        elif self.sound.speaking():
            u.button("sample", 512, 505, 342, 72, "Zatrzymaj próbkę", "close", CORAL)
        else:
            u.button("sample", 512, 505, 342, 72, "Posłuchaj Tosi", "sound", GOLD)
        note = (
            "Ustawienia testu znikną po jego zakończeniu."
            if self.testing
            else "Muzyka przycicha, gdy Tosia mówi."
        )
        u.text(note, 512, 569, 21, MILK, 970, 2)

    def parent(self, u):
        u.bg("sea")
        u.button("@home", 51, 49, icon="home")
        u.text(
            "Test rodzica" if self.testing else "Dla rodzica", 465, 49, 37, MILK, 284, 4
        )
        if not self.testing:
            u.button("report", 728, 47, 214, 65, "Raport", "lock", GOLD, 21)
        if not self.testing:
            u.button("updates", 202, 47, 212, 65, "Aktualizacje", "down", MINT, 21)
        u.button("log", 932, 46, 142, 65, "Dziennik")
        if self.testing:
            u.button("@end-trial", 143, 132, 239, 76, "Zakończ test", "close", CORAL)
        else:
            u.button("trial", 143, 132, 239, 76, "Testuj grę", "play", GOLD)
        u.button("audio", 391, 132, 232, 76, "Głośność", "sound", MINT)
        for i, (k, title) in enumerate(
            [
                ("still", "Mało ruchu"),
                ("easy", "Poziom"),
                ("rest", "Przerwa"),
            ]
        ):
            x = 596 + 163 * i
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
            or (
                self.errors[0]
                if self.errors
                else "To jest test. Zmiany znikną po jego zakończeniu."
                if self.testing
                else "Kopiuj tu tylko zaufane gry."
            ),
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
            u.button(
                "@volume",
                349 if self.testing else 512,
                518,
                260,
                72,
                "Głośność",
                "sound",
                GOLD,
            )
            if self.testing:
                u.button(
                    "@end-trial", 667, 518, 266, 70, "Zakończ test", "close", CORAL
                )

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
        self.sound.close()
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
        if self.restart:
            os.execl(
                "/bin/bash", "bash", str(self.player.data / "program/current/start.sh")
            )
