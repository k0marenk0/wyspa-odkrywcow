"""Przejdź każdą kartę, przepis i zestaw sylab z użyciem prawdziwych pól dotykowych."""

import json
import os
import tempfile
import unittest
from unittest.mock import patch

from core.engine import App, pg


class Extras(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(
            os.environ,
            HOME=tmp.name,
            XDG_DATA_HOME=tmp.name + "/data",
            XDG_STATE_HOME=tmp.name + "/state",
            SDL_VIDEODRIVER="dummy",
            SDL_AUDIODRIVER="dummy",
        )
        env.start()
        self.addCleanup(env.stop)
        self.a = App((1024, 600))
        self.addCleanup(self.a.close)

    def tap(self, *keys):
        a = self.a
        for key in keys:
            k = key if key != "?" else a.ui.cues[0]
            self.assertIn(k, a.ui.buttons, (k, a.screen))
            p = a.ui.buttons[k].center
            self.assertEqual(k, a.ui.at(p))
            a.pointer(2, pg.FINGERDOWN, p)
            a.pointer(2, pg.FINGERUP, p)
            self.assertNotEqual(a.screen, "error", a.store.log.read_text()[-360:])

    def start(self, k):
        self.tap("@list", "@start:" + k)
        if self.a.screen == "intro":
            self.tap("begin")
        return self.a.game

    def test_all_recipes(self):
        g = self.start("kuchnia")
        for r in range(-1, 10):
            if r >= 0:
                if r == 5:
                    self.tap("flip")
                self.tap(f"recipe{r}", "start")
            self.tap("bowl")
            for item, grams, icon in g.items:
                self.tap("tare")
                self.assertEqual(g.reading, 0)
                for _ in range(18):
                    if g.amount == grams:
                        break
                    self.tap("?")
                self.assertEqual(g.amount, grams)
                self.tap("ok")
            if r >= 0:
                self.tap("mix", "mix")
                if r == 0:
                    self.tap("@home")
                    g = self.start("kuchnia")
                    self.assertEqual((g.phase, g.turns), ("mix", 2))
                self.tap("mix", "steps", "return")
            self.assertEqual(g.phase, "end")
            self.tap("book")
        self.assertEqual(len(g.done), 10)
        self.assertIn("kuchnia", self.a.store.decor)

    def test_all_topics(self):
        g = self.start("english")
        a = g.atlas
        self.tap("menu")
        for n, t in enumerate(a.topics):
            self.tap("group:" + str(n))
            for c in range(7 if n == 5 else 1):
                if n == 5:
                    self.tap("area:" + str(c), "region")
                count = 3 if n == 5 else len(t["cards"])
                self.tap("hear", "quiz")
                for _ in range(count):
                    self.assertEqual(g.view, "quiz")
                    self.tap("hear")
                    self.assertTrue(self.a.sound.speaking(a.card[3]))
                    self.tap("?")
                    self.assertEqual(g.view, "again")
                    self.tap("next")
                self.assertEqual(g.view, "end")
                if n == 5:
                    self.tap("places")
            self.tap("menu")
        self.assertEqual(len(a.done), 119)
        self.tap("@home")
        self.assertEqual(len(self.start("english").atlas.done), 119)

    def test_every_word_both_modes(self):
        g = self.start("poczta")
        self.tap("SO", "sylaby")
        for mode in ("full", "gap"):
            for n in range(4):
                self.tap(f"set:{mode}:{n}")
                for _ in range(12):
                    self.tap("split")
                    self.assertTrue(self.a.sound.speaking("dziel" + str(g.reading.i)))
                    for part in g.reading.target:
                        self.tap("part:" + part)
                    self.assertEqual(g.reading.view, "win")
                    self.tap("read-next")
                self.tap("sylaby")
        self.assertEqual(len(g.reading.done), 96)
        self.tap("mail")
        self.assertEqual(g.count, 1)
        self.tap("WA")
        self.assertEqual(g.phase, "sail")

    def test_sizes_and_archive(self):
        g = self.start("paint")
        self.tap("blank", "width", "width:12", "canvas", "t:5", "width")
        self.a.pointer(5, pg.FINGERDOWN, (370, 352))
        self.a.pointer(5, pg.FINGERMOTION, (774, 352))
        self.a.pointer(5, pg.FINGERUP, (780, 352))
        self.assertEqual(g.width, 90)
        self.tap("done", "t:0")
        self.assertEqual(g.width, 12)
        self.tap("new")
        self.assertFalse(g.history)
        self.tap("menu", "gallery", "saved:-1")
        self.assertEqual(len(g.history), 1)
        self.tap("clear", "undo", "@home")
        g = self.start("paint")
        self.assertEqual(g.sizes, [12, 90])
        self.assertIn("-1", g.pages)
        self.tap("list")
        for i in range(20):
            if i % 5 == 0 and i:
                self.tap("next")
            self.tap(f"page{i}")
            self.assertTrue(g.ink)
            self.tap("t:5", "canvas", "t:0", "canvas")
            self.assertEqual(
                g.ink.get_at((381, 234)).a > 0,
                g.paper.get_at((381, 234)) == pg.Color("#193952"),
            )
            self.tap("list")
            for _ in range(i // 5):
                self.tap("next")

    def test_legacy_pages_and_progress(self):
        a = self.a
        legacy = {"0": [[4, 3, 6, [[210, 190]]]], "-1": [[0, 2, 6, [[21, 34]]]]}
        a.store.write("paint", {"pages": legacy})
        g = self.start("paint")
        self.tap("gallery", "saved:0", "menu", "list", "page0", "canvas", "@home")
        g = self.start("paint")
        for key, ops in legacy.items():
            self.assertEqual(g.pages[key], ops)
        self.assertIn("new0", g.pages)
        self.tap("@home")
        a.store.write("english", dict(i=94, echo=True))
        g = self.start("english")
        self.assertEqual(g.i, 94)
        self.tap("menu", "group:0", "right", "@home")
        g = self.start("english")
        self.assertEqual((g.atlas.index, g.view), (1, "learn"))

    def test_volume_child_and_market(self):
        a = self.a
        self.tap("@volume", "minus:music", "@back")
        self.assertEqual(a.screen, "map")
        self.assertEqual(a.sound.level("music"), 45)
        g = self.start("targ")
        self.tap("v1", "tray", "@back", "@volume", "toggle:voice", "@back")
        self.assertEqual(a.screen, "pause")
        self.tap("@back")
        self.assertEqual(g.items, [1])
        self.assertEqual(a.sound.level("voice"), 0)
        g.step = 1
        g.items = []
        a.draw()
        self.tap("@start:kuchnia")
        self.assertEqual(a.key, "kuchnia")
        self.tap("@home")
        self.assertEqual(self.start("targ").step, 1)

    def test_replay_preserves_side_lessons(self):
        a = self.a
        a.store.write("english", dict(i=94, echo=True, known=["atlas1-1"]))
        self.start("english")
        self.tap("@again", "@home")
        g = self.start("english")
        self.assertEqual((g.i, g.atlas.done), (0, {"atlas1-1"}))
        self.tap("@home")
        g = self.start("poczta")
        g.reading.done.add("gap0")
        g.level = len(g.levels) - 1
        g.new()
        g.pos, g.count, g.phase = g.target, 2, "end"
        a.draw()
        self.tap("@again", "@home")
        g = self.start("poczta")
        self.assertEqual((g.level, g.reading.done), (0, {"gap0"}))

    def test_audio_inventory(self):
        for key in ("english", "poczta", "kuchnia"):
            folder = self.a.catalog[key]["folder"] / "assets/voice"
            for name in json.loads((folder / "teksty.json").read_text()):
                self.assertGreater(
                    pg.mixer.Sound(str(folder / (name + ".ogg"))).get_length(), 0.18
                )
