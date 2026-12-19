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

    def key(self, key, mod=0):
        for e in (pg.KEYDOWN, pg.KEYUP):
            self.app.event(pg.event.Event(e, key=key, mod=mod))

    def activate(self, k):
        a = self.app
        for _ in range(len(a.ui.buttons) + 1):
            if a.ui.focus == k:
                self.key(pg.K_RETURN)
                return
            self.key(pg.K_TAB)
        self.fail(k)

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
        self.assertEqual(len(a.ui.buttons), 4)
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
            "fx",
            "voice",
            "music",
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
                    self.assertTrue(a.ui.cues, (key, a.game.save()))
                    act(a.ui.cues[0])
                    for j in range(5):
                        a.update(0.1)
                    a.draw()
                self.assertIn("@again", a.ui.buttons, (mode, key))
                self.assertEqual(len(a.stats()["done"]), 3)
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
        self.assertEqual(len(a.catalog), 4)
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
        self.mouse("@start:poczta")
        self.mouse("@say")
        self.assertTrue(a.ui.cues)
        for path in (ROOT / "assets/voice").glob("*.wav"):
            with wave.open(str(path)) as clip:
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
