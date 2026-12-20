import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

os.environ.update(
    SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1"
)
from core.data import ROOT, discover
from core.engine import App, pg
from core.ui import local, viewport


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        env = patch.dict(
            os.environ,
            HOME=str(home),
            XDG_DATA_HOME=str(home / "Gry"),
            XDG_STATE_HOME=str(home / "Stan"),
        )
        env.start()
        self.addCleanup(env.stop)
        net = patch.object(socket, "socket", side_effect=AssertionError("Sieć"))
        net.start()
        self.addCleanup(net.stop)
        self.app = App((1024, 768))
        self.addCleanup(lambda: self.app.close())

    def mouse(self, k, touch=False):
        a = self.app
        p = viewport(a.window.get_size())
        x, y = a.ui.buttons[k].center
        pt = (p.x + round(x * p.w / 1024), p.y + round(y * p.h / 600))
        if touch:
            for e in (pg.FINGERDOWN, pg.FINGERUP):
                a.event(
                    pg.event.Event(
                        e,
                        x=pt[0] / a.window.get_width(),
                        y=pt[1] / a.window.get_height(),
                        touch_id=2,
                        finger_id=1,
                    )
                )
        for e in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP):
            a.event(pg.event.Event(e, button=1, touch=touch, pos=pt))

        if a.screen == "intro" and k.startswith("@start:"):
            self.mouse("begin", touch)

    def key(self, key, mod=0):
        for e in (pg.KEYDOWN, pg.KEYUP):
            self.app.event(pg.event.Event(e, key=key, mod=mod))

    def activate(self, k):
        a = self.app
        for _ in range(len(a.ui.buttons) + 1):
            if a.ui.focus == k:
                self.key(pg.K_RETURN)
                if a.screen == "intro" and k.startswith("@start:"):
                    self.activate("begin")
                return
            self.key(pg.K_TAB)
        self.fail(k)

    def test_intro_and_auto_advance(self):
        a = self.app
        for key in ("targ", "poczta", "latarnia"):
            a.action("@start:" + key)
            self.assertEqual(a.screen, "intro")
            self.assertTrue(
                a.sound.speaking("circuit" if key == "latarnia" else "intro-" + key)
            )
            self.mouse("begin")
            self.mouse("@home")
            a.action("@start:" + key)
            self.assertEqual(a.screen, "game")
            self.mouse("@home")
        self.mouse("@start:targ")
        for _ in range(60):
            if a.game.step == 3:
                break
            self.mouse(a.ui.cues[0])
        self.assertEqual(a.game.step, 3)
        a.sound.stop_voice()
        for _ in range(45):
            a.update(0.1)
        self.assertEqual((a.game.order, a.game.step), (1, 0))
        self.mouse("@home")
        self.key(pg.K_p, pg.KMOD_CTRL)
        self.mouse("trial")
        self.mouse("trial-new")
        a.action("@start:targ")
        self.assertEqual(a.screen, "intro")

    def test_update_panel(self):
        from core import updates

        a = self.app
        self.key(pg.K_p, pg.KMOD_CTRL)
        with patch.object(
            updates, "fetch", return_value=b'{"version":"1.1","build":2}'
        ):
            self.mouse("updates")
            if a.updater.job:
                a.updater.job.result(2)
            a.draw()
            self.assertEqual(a.updater.state, "latest")
        with patch.object(
            updates,
            "fetch",
            return_value=json.dumps(
                {"version": "1.5", "build": updates.BUILD + 1, "sha256": "abc"}
            ).encode(),
        ):
            self.mouse("check")
            if a.updater.job:
                a.updater.job.result(2)
            a.draw()
            self.assertIn("install", a.ui.buttons)
            with self.assertRaises(ValueError):
                updates.install(a.updater.info)
        with patch.object(updates, "install") as install:
            self.mouse("install")
            if a.updater.job:
                a.updater.job.result(2)
            a.draw()
            install.assert_called_once()
            self.assertIn("restart", a.ui.buttons)
        self.mouse("restart")
        self.assertTrue(a.restart)

    # New adventures.
    def test_new_campaigns(self):
        a = self.app
        for key in ["english", "sklep"]:
            self.mouse("@list")
            self.mouse("@start:" + key)
            for _ in range(350):
                self.assertEqual(a.screen, "game")
                if "@again" in a.ui.buttons:
                    break
                self.assertTrue(a.ui.cues, a.game.save())
                self.mouse(a.ui.cues[0])
            self.assertIn("@again", a.ui.buttons)
            self.assertIn(key, a.store.decor)
            self.mouse("@home")
        self.assertTrue(a.store.profile["journal"])

    def test_drawing_and_fill(self):
        a = self.app
        self.mouse("@list")
        self.mouse("@start:paint")
        self.mouse("blank")
        for kind in range(4):
            self.mouse("t:" + str(kind))
            a.pointer(2, pg.FINGERDOWN, (101, 260))
            a.pointer(2, pg.FINGERMOTION, (134, 308))
            a.pointer(2, pg.FINGERUP, (174, 338))
            self.assertTrue(a.game.history)
            self.mouse("undo")
        self.mouse("menu")
        self.mouse("list")
        self.mouse("page0")
        original = pg.image.tobytes(a.game.paper, "RGB")
        self.mouse("canvas")
        changed = pg.image.tobytes(a.game.paper, "RGB")
        self.assertNotEqual(original, changed)
        self.mouse("@home")
        self.mouse("@list")
        self.mouse("@start:paint")
        self.mouse("list")
        self.mouse("page0")
        self.assertEqual(changed, pg.image.tobytes(a.game.paper, "RGB"))
        self.mouse("undo")
        self.assertEqual(original, pg.image.tobytes(a.game.paper, "RGB"))
        self.assertNotIn("journal", a.store.profile)

    def test_delayed_help_and_pin(self):
        a = self.app
        self.mouse("@list")
        self.mouse("@start:english")
        a.sound.stop_voice()
        a.update(11)
        self.assertEqual(a.hint_stage, 0)
        a.update(2)
        self.assertEqual(a.hint_stage, 1)
        self.assertFalse(a.sound.speaking())
        a.update(7)
        self.assertEqual(a.hint_stage, 2)
        self.assertTrue(a.sound.speaking("en0"))
        a.sound.stop_voice()
        a.update(33)
        self.assertFalse(a.sound.speaking())
        self.mouse(
            next(k for k in a.ui.buttons if k.startswith("pick") and k != a.ui.cues[0])
        )
        self.mouse(a.ui.cues[0])
        self.key(pg.K_p, pg.KMOD_CTRL)
        self.mouse("report")
        for _ in range(2):
            for k in "2468":
                self.mouse(k)
            self.mouse("enter")
        self.assertEqual(a.screen, "journal")
        row = next(iter(a.store.profile["journal"].values()))
        self.assertEqual(
            (row["solo"], row["attempts"], row["wrong"], row["help"]), (0, 2, 1, 1)
        )
        a.update(61)
        self.assertEqual(a.screen, "parent")
        a.draw()
        self.mouse("report")
        for k in "1111":
            self.mouse(k)
        self.mouse("enter")
        self.assertEqual(a.screen, "pin")

    def test_locked_circuit(self):
        a = self.app
        self.mouse("@start:latarnia")
        a.game.level = 8
        a.game.lit = True
        a.action("next")
        self.assertFalse(any(k.startswith("t") for k in a.ui.buttons))
        self.mouse("power")
        self.mouse("power")
        self.assertFalse(a.game.lit)
        self.mouse("power")
        while a.ui.cues[0] != "power":
            self.mouse(a.ui.cues[0])
        self.assertFalse(a.game.lit)
        self.mouse("power")
        self.assertTrue(a.game.lit)

    def test_map_targets(self):
        from itertools import combinations

        from core.mapa import SLOTS

        a = self.app
        builtin = {k for k, m in a.catalog.items() if m["builtin"]}
        self.assertEqual(len(builtin), 8)
        self.assertEqual(
            sorted(a.catalog[k]["map_slot"] for k in builtin), list(range(1, 9))
        )

        def check():
            a.draw()
            self.assertEqual(a.screen, "map")
            buttons = a.ui.buttons
            self.assertEqual(
                {k for k in buttons if k.startswith("@start:") and "#" not in k},
                {"@start:" + k for k in builtin},
            )
            for k, box in buttons.items():
                self.assertTrue(a.ui.screen.get_rect().contains(box), k)
                self.assertGreaterEqual(min(box.size), 64, k)
                self.assertEqual(a.ui.at(box.center), k)
            for x, y in combinations(buttons, 2):
                self.assertFalse(buttons[x].colliderect(buttons[y]), (x, y))
            for key in builtin:
                x, y, h = SLOTS[a.catalog[key]["map_slot"] - 1]
                for point in [(x, y), (x, y - h // 2), (x, y - h)]:
                    self.assertEqual(a.ui.at(point), "@start:" + key)

        check()
        self.mouse("@start:paint")
        self.mouse("@home")
        self.mouse("@lock")
        check()
        self.assertIn("@start:paint#last", a.ui.buttons)
        files = self.files()
        self.key(pg.K_p, pg.KMOD_CTRL)
        for choice in ("trial-new", "trial-copy"):
            self.mouse("trial")
            self.mouse(choice)
            check()
            self.assertIn("@volume", a.ui.buttons)
            self.mouse("@start:warsztat")
            self.mouse("@home")
            self.mouse("@end-trial")
            self.assertEqual(files, self.files())

    def test_map_touch_and_mouse(self):
        from core.mapa import SLOTS

        a = self.app
        for size in [(1024, 768), (1366, 768), (1920, 1080)]:
            a.window = pg.display.set_mode(size)
            v = viewport(size)
            for k, info in a.catalog.items():
                x, y, h = SLOTS[info["map_slot"] - 1]
                for tap_y, touch in ((y, False), (y - h // 2, True)):
                    a.render()
                    point = (
                        v.x + round(x * v.w / 1024),
                        v.y + round(tap_y * v.h / 600),
                    )
                    if touch:
                        for e in (pg.FINGERDOWN, pg.FINGERUP):
                            a.event(
                                pg.event.Event(
                                    e,
                                    touch_id=7,
                                    finger_id=1,
                                    x=point[0] / size[0],
                                    y=point[1] / size[1],
                                )
                            )
                    else:
                        for e in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP):
                            a.event(pg.event.Event(e, pos=point, button=1, touch=False))
                    self.assertEqual(a.key, k)
                    if a.screen == "intro":
                        self.mouse("begin", touch)
                    self.assertEqual(a.screen, "game")
                    self.mouse("@home", touch)
                    self.assertEqual(a.screen, "map")
                    self.assertIn("@start:" + k + "#last", a.ui.buttons)

    def test_map_navigation(self):
        a = self.app
        a.store.options["still"] = True
        a.draw()
        frozen = pg.image.tobytes(a.ui.screen, "RGB")
        a.update(2.5)
        a.draw()
        self.assertTrue(frozen == pg.image.tobytes(a.ui.screen, "RGB"))
        self.key(pg.K_TAB)
        for top, bottom in zip(
            ("targ", "poczta", "latarnia", "warsztat"),
            ("sklep", "english", "paint", "kuchnia"),
        ):
            self.assertEqual(a.ui.focus, "@start:" + top)
            self.key(pg.K_DOWN)
            self.assertEqual(a.ui.focus, "@start:" + bottom)
            self.key(pg.K_UP)
            self.assertEqual(a.ui.focus, "@start:" + top)
            self.key(pg.K_RIGHT)
        for k in a.catalog:
            self.activate("@start:" + k)
            self.assertEqual((a.screen, a.key), ("game", k))
            self.activate("@home")

    def test_resolutions(self):
        a = self.app
        for size in [(1024, 768), (1366, 768), (1920, 1080)]:
            a.window = pg.display.set_mode(size)
            v = viewport(size)
            self.assertIsNone(local(v, (0, 0)))
            self.assertEqual(local(v, v.center), (512, 300))
            for k in ("latarnia", "poczta", "targ"):
                a.render()
                self.mouse("@start:" + k, True)
                a.render()
                self.assertEqual(a.screen, "game")
                self.assertTrue(
                    all(b.w >= 64 and b.h >= 64 for b in a.ui.buttons.values())
                )
                self.mouse("@home")
                self.assertEqual(a.screen, "map")

    def test_duplicate_touch_and_real_mouse(self):
        self.mouse("@start:latarnia", True)
        self.mouse("t20", True)
        self.assertTrue(self.app.game.lit)
        self.mouse("next")
        self.assertEqual(self.app.game.level, 1)
        a = self.app
        for finger, k in [(1, "t10"), (2, "t22")]:
            x, y = a.ui.buttons[k].center
            a.event(
                pg.event.Event(
                    pg.FINGERDOWN,
                    touch_id=3,
                    finger_id=finger,
                    x=x / 1024,
                    y=(y + 84) / 768,
                )
            )
        a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        self.assertIsNone(a.press)
        self.assertEqual(a.screen, "pause")
        self.key(pg.K_ESCAPE)
        self.assertEqual(a.game.board[0][1], "_")
        a.event(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE, mod=0))
        a.event(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE, mod=0))
        self.assertEqual(a.screen, "pause")

    def test_keyboard_menu(self):
        self.activate("@list")
        a = self.app
        self.assertEqual(len(a.ui.buttons), 9)
        self.key(pg.K_RIGHT)
        self.key(pg.K_DOWN)
        self.activate("@start:targ")
        self.activate("@help")
        self.assertEqual(a.stats()["help"], 1)
        self.activate("@say")
        self.activate("@back")
        self.activate("@home")
        self.key(pg.K_p, pg.KMOD_CTRL)
        self.assertEqual(a.screen, "parent")
        for k in (
            "audio",
            "toggle:fx",
            "toggle:voice",
            "toggle:music",
            "@back",
            "still",
            "easy",
            "rest",
            "refresh",
            "@home",
            "@port",
            "@list",
            "@home",
            "@close",
            "@home",
        ):
            self.activate(k)
        self.assertEqual(a.screen, "map")

    def files(self):
        return {p.name: p.read_bytes() for p in self.app.player.saves.iterdir()}

    def test_parent_trials_preserve_saves(self):
        a = self.app
        self.mouse("@start:targ")
        self.mouse("v1")
        self.mouse("tray")
        self.mouse("@help")
        self.key(pg.K_p, pg.KMOD_CTRL)
        a.player.decor["poczta"] = [205, 256]
        a.player.stats["poczta"] = dict(done=["1", "2", "3"], help=2)
        a.player.commit()
        a.playtime = 42
        original = self.files()
        for copy in (True, False):
            self.mouse("trial", True)
            self.mouse("trial-copy" if copy else "trial-new", True)
            self.assertTrue(a.testing)
            self.assertEqual(a.playtime, 0)
            self.assertEqual("poczta" in a.store.decor, copy)
            self.assertEqual("@start:targ#last" in a.ui.buttons, copy)
            self.mouse("@start:targ#last" if copy else "@start:targ")
            self.assertEqual(a.game.items, [1] if copy else [])
            self.assertEqual(a.stats()["help"], 1 if copy else 0)
            self.mouse("@help")
            self.mouse("v1")
            self.mouse("tray")
            self.mouse("@home")
            self.mouse("@start:targ#last")
            self.assertEqual(a.game.items, [1, 1] if copy else [1])
            self.mouse("@home")
            self.mouse("@start:latarnia")
            for _ in range(220):
                if "@again" in a.ui.buttons:
                    break
                self.mouse(a.ui.cues[0])
                a.update(0.1)
                a.draw()
            self.assertEqual(len(a.stats()["done"]), 5)
            self.mouse("@port")
            self.assertIn("latarnia", a.store.decor)
            self.mouse("decor:poczta" if copy else "decor:latarnia")
            self.mouse("place")
            self.key(pg.K_p, pg.KMOD_CTRL)
            self.mouse("still")
            self.mouse("audio")
            self.mouse("toggle:voice")
            self.key(pg.K_ESCAPE)
            self.assertFalse(a.option("voice"))
            self.assertNotIn("trial", a.ui.buttons)
            self.assertEqual(self.files(), original)
            if copy:
                self.mouse("@home")
                self.mouse("@start:targ")
                self.key(pg.K_ESCAPE)
            self.mouse("@end-trial")
            self.assertFalse(a.testing)
            self.assertEqual(a.screen, "parent")
            self.assertEqual(a.playtime, 42)
            self.assertTrue(a.option("voice"))
            self.assertFalse(a.option("still"))
            self.assertEqual(a.player.decor, {"poczta": [205, 256]})
            self.assertEqual(a.player.stats["targ"]["help"], 1)
            a.save()
            self.assertEqual(self.files(), original)
        self.mouse("@home")
        self.mouse("@start:targ#last")
        self.assertEqual(a.game.items, [1])

    def test_exit_mid_trial_and_bad_copy(self):
        a = self.app
        self.mouse("@start:targ")
        self.mouse("v1")
        self.mouse("tray")
        self.mouse("@home")
        (a.store.saves / "targ.json").write_text("{")
        original = self.files()
        self.key(pg.K_p, pg.KMOD_CTRL)
        self.activate("trial")
        self.activate("trial-copy")
        self.mouse("@start:targ#last")
        self.assertEqual(a.game.items, [1])  # backup
        self.mouse("@help")
        self.mouse("@home")
        self.mouse("@end-trial")
        self.mouse("trial")
        self.mouse("trial-new")
        self.mouse("@start:latarnia")
        self.mouse("t20")
        self.mouse("next")
        a.event(pg.event.Event(pg.QUIT))
        a.close()
        self.app = a = App((1024, 768))
        self.assertFalse(a.testing)
        self.assertEqual(self.files(), original)
        self.assertNotIn("latarnia", a.store.stats)
        self.assertIn("@start:targ#last", a.ui.buttons)

    def test_volume_and_preview(self):
        a = self.app
        a.store.options.update(voice=False, music=True, fx=True)
        a.close()
        self.app = a = App((1024, 768))
        self.key(pg.K_p, pg.KMOD_CTRL)
        self.mouse("audio")
        s = a.sound
        self.assertEqual(s.level("voice"), 0)
        self.assertNotIn("sample", a.ui.buttons)
        self.mouse("toggle:voice")
        self.mouse("slider:voice", True)
        self.assertEqual(s.level("voice"), 50)
        self.mouse("sample")
        self.assertTrue(s.speaking())
        self.assertAlmostEqual(s.voice.get_volume(), 0.5, delta=0.01)
        a.update(0.15)
        self.assertAlmostEqual(s.music.get_volume(), 0.16, delta=0.01)
        self.mouse("sample")
        self.assertFalse(s.speaking())
        for _ in range(8):
            a.update(0.1)
        self.assertAlmostEqual(s.music.get_volume(), 0.50, delta=0.01)
        box = a.ui.buttons["slider:music"]
        y = box.centery + 84
        a.pointer(2, pg.FINGERDOWN, (box.centerx, y))
        a.pointer(2, pg.FINGERMOTION, (box.right + 30, y))
        self.assertEqual(s.level("music"), 100)
        a.pointer(2, pg.FINGERUP, (box.left - 10, y))
        self.assertEqual(s.level("music"), 0)
        self.assertFalse(s.music.get_busy())
        self.mouse("toggle:music")
        self.assertEqual(s.level("music"), 100)
        self.mouse("minus:fx")
        self.assertAlmostEqual(s.fx.get_volume(), 0.6, delta=0.01)
        self.mouse("toggle:fx")
        a.ui.focus = "slider:voice"
        self.key(pg.K_RIGHT)
        a.close()
        self.app = a = App((1024, 768))
        self.assertEqual(a.sound.level("voice"), 55)
        self.assertEqual(a.sound.level("music"), 100)
        self.assertEqual(a.sound.level("fx"), 0)
        a.sound.toggle("fx")
        self.assertEqual(a.sound.level("fx"), 60)

    def test_market_voice(self):
        a = self.app
        self.mouse("@story", True)
        self.assertTrue(a.sound.speaking("story"))
        self.activate("@story")
        self.assertFalse(a.sound.speaking())
        self.mouse("@story")
        self.mouse("@start:targ")
        self.assertTrue(a.sound.speaking("pack"))
        clip = a.sound.voice.get_sound()
        self.mouse("v1")
        self.assertIsNone(a.sound.pending)
        self.mouse("tray")
        self.assertIsNone(a.sound.pending)
        self.assertIs(clip, a.sound.voice.get_sound())
        self.mouse("v1")
        self.mouse("@say")
        self.assertIsNone(a.sound.pending)
        self.assertIsNot(clip, a.sound.voice.get_sound())
        self.mouse("@home")
        folder = a.store.data / "voice"
        shutil.copyfile(ROOT / "assets/voice/preview.wav", folder / "pack.wav")
        a.sound.say("pack-2")
        self.assertAlmostEqual(
            a.sound.voice.get_sound().get_length(),
            pg.mixer.Sound(str(folder / "pack.wav")).get_length(),
        )

    def test_all_quests(self):
        a = self.app
        for mode, act in [
            ("keyboard", self.activate),
            ("mouse", self.mouse),
            ("touch", lambda key: self.mouse(key, True)),
        ]:
            for key in ("latarnia", "targ", "poczta"):
                act("@start:" + key)
                if "@again" in a.ui.buttons:
                    act("@again")
                for i in range(250):
                    self.assertEqual(a.screen, "game", key)
                    if "@again" in a.ui.buttons:
                        break
                    if key == "poczta" and not a.ui.cues and a.game.blocked:
                        a.update(0.1)
                        a.draw()
                        continue
                    self.assertTrue(a.ui.cues, (key, a.game.save()))
                    act(a.ui.cues[0])
                    for j in range(5):
                        a.update(0.1)
                    a.draw()
                self.assertIn("@again", a.ui.buttons, (mode, key))
                self.assertEqual(len(a.stats()["done"]), 5 if key == "latarnia" else 6)
                act("@port")
                self.assertIn(key, a.store.decor)
                act("@home")
        self.activate("@port")
        self.activate("decor:targ")
        self.key(pg.K_RIGHT)
        self.activate("done")
        x = a.store.decor["targ"]
        a.close()
        self.app = App((1366, 768))
        self.assertEqual(self.app.store.decor["targ"], x)

    def test_resume_and_backup(self):
        a = self.app
        self.mouse("@start:targ")
        for _ in range(2):
            self.mouse("v1")
            self.mouse("tray")
            self.mouse("@home")
            self.mouse("@start:targ#last")
        self.assertEqual(a.game.items, [1, 1])
        a.close()
        self.app = a = App((1024, 768))
        self.mouse("@start:targ#last")
        self.assertEqual(a.game.items, [1, 1])
        self.mouse("@home")
        (a.store.saves / "targ.json").write_text("{")
        self.mouse("@start:targ")
        self.assertEqual(a.game.items, [1])
        self.assertTrue((a.store.saves / "targ.damaged").exists())

    def test_extension(self):
        a = self.app
        base = a.store.games
        subprocess.run(
            [sys.executable, "nowa_gra.py", "nowa", "Nowa gra", "--do", str(base)],
            check=True,
        )
        a.action("@parent")
        a.action("refresh")
        self.assertEqual(len(a.catalog), 9)
        a.action("@home")
        self.mouse("@port")
        self.mouse("@new")
        self.mouse("@start:nowa")
        self.mouse("1")
        self.assertEqual(a.game.index, 1)
        self.mouse("@home")
        folder = base / "nowa"
        desc = json.loads((folder / "game.json").read_text("utf8"))
        desc["title"] = "Nowy tytuł"
        (folder / "game.json").write_text(json.dumps(desc))
        shutil.copytree(folder, base / "zz-duplikat")
        for key, edit in [
            ("zle", {"api_version": 9}),
            ("sciezka", {"cover": "../nowa/assets/cover.png"}),
            ("awaria", {}),
            ("wyjatek", {}),
            ("ok", {}),
        ]:
            dest = base / key
            shutil.copytree(folder, dest)
            (dest / "game.json").write_text(json.dumps(dict(desc, id=key, **edit)))
        (base / "awaria/game.py").write_text("raise RuntimeError('test')")
        (base / "wyjatek/game.py").write_text(
            "class Game:\n def __init__(self,*args): pass\n def prompt(self): return ('test','tip',1)\n def draw(self,u): raise ValueError()"
        )
        (base / "brak").mkdir()
        (base / "brak/game.json").write_text("{")
        a.catalog, a.errors = discover(base)
        self.assertEqual(len(a.errors), 4)
        self.assertIn("awaria", a.catalog)
        a.action("@list")
        self.activate("@next")
        self.activate("@prev")
        for k in ("awaria", "wyjatek"):
            a.action("@start:" + k)
            self.assertEqual(a.screen, "error")
            a.action("@list")
        a.action("@start:nowa")
        self.assertEqual(a.game.index, 1)

    def test_no_sound(self):
        a = self.app
        a.close()
        self.app = a = App((1024, 600))
        a.sound.ok = False
        self.key(pg.K_p, pg.KMOD_CTRL)
        self.mouse("audio")
        self.assertNotIn("sample", a.ui.buttons)
        self.mouse("minus:voice")
        self.assertEqual(a.sound.level("voice"), 85)
        self.mouse("@back")
        self.mouse("@home")
        self.assertNotIn("@story", a.ui.buttons)
        self.mouse("@start:poczta")
        self.mouse("@say")
        self.assertTrue(a.ui.cues)

    def test_voice_library(self):
        folder = ROOT / "assets/voice"
        script = json.loads((folder / "teksty.json").read_text("utf8"))
        self.assertEqual(set(script), {p.stem for p in folder.glob("*.wav")})
        for key in script:
            path = folder / (key + ".wav")
            with wave.open(str(path)) as clip:
                self.assertEqual(clip.getparams()[:3], (1, 2, 22050))
                self.assertGreater(clip.getnframes(), clip.getframerate() * 0.5)

    def test_drag_break_and_lock(self):
        a = self.app

        def xy(k):
            x, y = a.ui.buttons[k].center
            return x, y + 84

        a.pointer(2, pg.FINGERDOWN, xy("@lock"))
        for _ in range(31):
            a.update(0.1)
        self.assertEqual(a.screen, "parent")
        a.action("rest")
        a.action("@home")
        self.mouse("@start:targ")
        a.pointer(2, pg.FINGERDOWN, xy("v1"))
        a.pointer(2, pg.FINGERMOTION, xy("tray"))
        a.pointer(2, pg.FINGERUP, xy("tray"))
        self.assertEqual(a.game.items, [1])
        a.playtime = 599.99
        a.update(0.1)
        self.assertEqual(a.screen, "break")
        a.draw()
        self.mouse("@back")
        self.mouse("@home")
        self.mouse("@start:poczta")
        self.mouse("SO")
        self.mouse("WA")
        a.pointer(3, pg.FINGERDOWN, xy("cell02"))
        a.pointer(3, pg.FINGERMOTION, xy("cell12"))
        a.update(0.1)
        self.assertEqual(a.game.pos, (1, 2))
        a.pointer(3, pg.FINGERUP, xy("cell12"))
        self.key(pg.K_RIGHT)
        for _ in range(4):
            a.update(0.1)
        self.assertEqual(a.game.pos, (2, 2))
        self.key(pg.K_F11)
        self.assertTrue(a.full)
        self.key(pg.K_F11)
        self.assertFalse(a.full)

    def test_no_device(self):
        # Fresh process with a deliberately unavailable SDL audio backend.
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                """from core.engine import App
a=App((1024,600))
assert not a.sound.ok
a.action('@start:latarnia')
a.action('begin')
a.action('@say')
assert a.ui.cues==['t20']
a.close()
""",
            ],
            check=True,
            env=dict(os.environ, SDL_AUDIODRIVER="none-available"),
        )

    def test_module_isolation(self):
        a = self.app
        for n in ("jedna", "druga"):
            folder = a.store.games / n
            shutil.copytree(ROOT / "template", folder)
            spec = json.loads((folder / "game.json").read_text())
            spec["id"] = n
            (folder / "game.json").write_text(json.dumps(spec))
            (folder / "helper.py").write_text(f"value='{n}'")
            with (folder / "game.py").open("a") as f:
                f.write("\nfrom .helper import value\nGame.test=value\n")
        a.catalog, _ = discover(a.store.games)
        for n in ("jedna", "druga", "jedna"):
            a.action("@start:" + n)
            self.assertEqual(a.game.test, n)
            a.action("@home")
