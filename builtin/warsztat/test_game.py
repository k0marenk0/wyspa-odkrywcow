"""End-to-end tests, using real 1024x600 touch targets and temporary profiles."""

import math
import os
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from core.engine import App, pg

from .lab import Lab, World
from .model import CHAPTERS, plan


class Workshop(unittest.TestCase):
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
        self.tap("@start:warsztat")
        self.g = self.a.game

    def tap(self, src, dest=None):
        a = self.a
        start = a.ui.buttons[src].center
        self.assertEqual(a.ui.at(start), src)
        end = a.ui.buttons[dest].center if dest else start
        a.pointer(2, pg.FINGERDOWN, start)
        if dest:
            a.pointer(2, pg.FINGERMOTION, end)
        a.pointer(2, pg.FINGERUP, end)
        self.assertNotEqual(a.screen, "error", a.store.log.read_text()[-450:])

    def test_all_postcards_fingers_and_rewards(self):
        a, g = self.a, self.g
        self.tap("school")
        self.tap("chapter:0")
        self.tap("task:0")
        self.assertEqual(len(set(level["story"] for level in g.levels)), 49)
        for i in range(49):
            with self.subTest(i=i):
                self.assertEqual((g.view, g.index), ("intro", i))
                self.assertEqual(g.prompt()[1], f"bruno-task{i}")
                with wave.open(
                    str(
                        Path(__file__).parent
                        / "assets"
                        / "voice"
                        / (g.prompt()[1] + ".wav")
                    )
                ) as clip:
                    self.assertGreater(clip.getnframes() / clip.getframerate(), 3)
                self.tap("begin")
                for j in range(len(g.p.slots)):
                    src, dest = a.ui.cues
                    if j % 2:
                        self.tap(src, dest)
                    else:
                        self.tap(src)
                        self.tap(dest)
                self.assertEqual(a.ui.cues, ["run"])
                self.tap("run")
                if g.view == "turn":
                    for _ in range(8):
                        self.tap("crank")
                a.update(3.1)
                a.draw()
                self.assertEqual(g.view, "win")
                self.assertEqual(g.new_prize, i == CHAPTERS[g.p.c][-1])
                self.tap("next")
        self.assertEqual(g.view, "prizes")
        self.assertEqual(len(g.done), 49)
        self.assertEqual(len(a.stats()["done"]), 49)
        self.assertEqual(len(a.store.profile["journal"]), 7)
        self.assertEqual(
            sum(r["solo"] for r in a.store.profile["journal"].values()), 49
        )
        self.tap("@home")
        self.tap("@port")
        self.tap("@start:warsztat#prizes")
        for c in range(7):
            self.tap("prize:" + str(c))
            self.tap("prizes")
        self.tap("hub")
        self.tap("gallery")
        self.tap("lab:0")
        self.assertEqual(len(a.game.lab.palette), 13)

    def test_story_plays_once_and_can_be_repeated(self):
        a = self.a
        self.tap("hard")
        self.tap("chapter:2")
        self.tap("task:19")
        self.tap("begin")
        with patch.object(a.sound, "say") as say:
            self.tap("story")
            say.assert_called_once_with("bruno-task19")
            self.tap("begin")
            self.tap("take:frame", "put:frame:0")
            self.assertEqual(say.call_count, 1)
            self.tap("story")
            self.assertEqual(say.call_count, 2)
            self.tap("begin")
            self.assertIn("frame", a.game.placed)

    def test_resume_replay_mistake_help_and_report(self):
        a, g = self.a, self.g
        a.store.options.update(still=True, voice=False)
        self.tap("school")
        self.tap("chapter:0")
        self.tap("task:2")
        self.tap("begin")
        self.tap("take:short", "put:slope:0")
        self.tap("story")
        self.tap("@say")
        self.tap("begin")
        self.tap("@home")
        self.tap("@start:warsztat#last")
        self.tap("begin")
        g = a.game
        self.assertEqual(g.placed, {"slope": ("short", 0)})
        self.tap("take:box", "put:cargo:0")
        self.tap("run")
        a.update(1)
        a.draw()
        self.assertFalse(g.ok)
        self.assertEqual(g.view, "build")
        a.update(13)
        self.assertEqual(a.hint_stage, 1)
        self.tap("take:long", "put:slope:0")
        self.tap("run")
        a.update(1)
        self.assertEqual(g.done, {2})
        log = next(iter(a.store.profile["journal"].values()))
        self.assertEqual(
            (log["attempts"], log["wrong"], log["help"], log["solo"]), (2, 1, 1, 0)
        )

    def test_sandbox_drag_key_demo_and_save(self):
        a, g = self.a, self.g
        self.tap("gallery")
        self.tap("lab:1")
        self.tap("test")
        for _ in range(200):
            a.update(0.02)
        self.assertTrue(g.lab.world.on)
        self.tap("test")
        self.tap("gallery")
        self.tap("lab:0")
        self.tap("take:ramp", "bench")
        self.tap("rotate")
        self.assertEqual(len(g.lab.parts), 1)
        a.pointer(2, pg.FINGERDOWN, (382, 295))
        a.pointer(2, pg.FINGERMOTION, (200, 332))
        a.pointer(2, pg.FINGERUP, (200, 332))
        self.assertEqual(g.lab.parts[0][1:3], [168, 212])
        a.ui.focus = "bench"
        a.keyboard(pg.event.Event(pg.KEYDOWN, key=pg.K_RIGHT, mod=0))
        self.assertEqual(g.lab.parts[0][1:3], [192, 212])
        self.tap("delete")
        self.tap("undo")
        self.tap("take:ball")
        self.tap("bench")
        self.tap("test")
        a.update(0.1)
        self.tap("@home")
        self.tap("@start:warsztat#last")
        self.assertEqual(a.game.lab.parts, g.lab.parts)
        self.assertIsNone(a.game.lab.world)
        self.assertFalse(a.store.profile.get("journal"))

    def test_physics_and_finger_turn(self):
        a, g = self.a, self.g
        g.start(12)
        a.draw()
        self.tap("begin")
        self.tap(*a.ui.cues)
        self.tap("run")
        for i in range(50):
            angle = math.tau * i / 24
            p = round(532 + 63 * math.cos(angle)), round(224 + 63 * math.sin(angle))
            a.pointer(2, pg.FINGERDOWN if i == 0 else pg.FINGERMOTION, p)
        a.pointer(2, pg.FINGERUP, p)
        self.assertEqual(g.view, "win")
        sim = World(
            [
                ["cog", 240, 150, 0],
                ["cog", 310, 150, 0],
                ["lever", 500, 160, 0],
                ["rope", 581, 32, 0.7],
                ["cart", 170, 210, 0],
                ["fan", 224, 271, 0],
                ["magnet", 590, 212, 0],
                ["wheel", 466, 290, 0],
                ["spring", 340, 300, 0],
            ]
        )
        for _ in range(40):
            sim.step(1 / 60)
        self.assertLess(sim.bodies[0].angle * sim.bodies[1].angle, 0)
        self.assertEqual(len(sim.extra[4]), 2)
        self.assertEqual(len(Lab.example()), 5)

    def test_models(self):
        for i in range(49):
            p = plan(i)
            self.assertTrue(p.solutions)
            for solution in p.solutions:
                self.assertTrue(p.assess(solution)[0])
                self.assertIsNone(p.hint(solution))
        self.assertFalse(plan(2).assess(dict(slope=("short", 0), cargo=("box", 0)))[0])
        self.assertTrue(plan(7).assess(dict(support=("pivot", 2)))[0])
        self.assertFalse(plan(7).assess(dict(support=("pivot", 1)))[0])

    def test_trial_files_untouched(self):
        a = self.a
        self.tap("gallery")
        self.tap("lab:0")
        self.tap("take:ramp", "bench")
        self.tap("@home")

        def files():
            return {p.name: p.read_bytes() for p in a.store.saves.iterdir()}

        for key in ("trial-new", "trial-copy"):
            a.action("@parent")
            a.action("trial")
            before = files()
            a.action(key)
            a.action("@start:warsztat")
            self.tap("gallery")
            self.tap("lab:0")
            self.tap("take:ball", "bench")
            a.end_trial()
            self.assertEqual(before, files())
