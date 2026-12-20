import json
import unittest
from pathlib import Path
from unittest.mock import Mock

from .game import BOWL, Game


class Scale(unittest.TestCase):
    def setUp(self):
        self.ctx = Mock(folder=Path(__file__).parent)
        self.game = Game(self.ctx, None)

    def test_tare_and_resume(self):
        g = self.game
        self.assertEqual(len(g.recipes), 10)
        g.action("book")
        self.assertEqual(g.phase, "place")
        g.action("bowl")
        self.assertEqual(g.reading, BOWL)
        g.action("tare")
        self.assertEqual(g.reading, 0)
        g.action("dose100")
        g.action("dose5")
        g.action("ok")
        self.ctx.miss.assert_called_once()
        g = Game(self.ctx, json.loads(json.dumps(g.save())))
        self.assertEqual(g.reading, 105)
        g.action("dose-5")
        g.action("ok")
        self.assertEqual((g.phase, g.i, g.reading), ("tare", 1, 100))
        g.action("tare")
        self.assertEqual((g.amount, g.reading), (0, 0))

    def test_amounts(self):
        self.assertEqual(
            [x[1] for x in self.game.recipes[0]["items"]], [150, 250, 150, 100, 15, 1]
        )
        for r in self.game.recipes:
            self.assertTrue(
                all(type(g) is int and 0 < g <= 400 for _, g, _ in r["items"])
            )
            self.assertTrue(r["steps"])
