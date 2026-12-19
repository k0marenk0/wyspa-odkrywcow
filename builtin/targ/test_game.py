import json
import unittest
from pathlib import Path
from unittest.mock import Mock

from .game import VALUES, Game, possible, tilt


class Market(unittest.TestCase):
    def test_change(self):
        for coins in ([2, 2], [2, 1, 1], [1, 1, 1, 1]):
            g = Game(Mock(folder=Path(__file__).parent), None)
            g.step = 2
            g.drag("v5", "tray")
            self.assertLess(g.diff, 0)
            g.action("undo")
            for v in coins:
                g.action("v" + str(v))
                g.action("tray")
            self.assertEqual(g.diff, 0)
            g.action("ok")
            self.assertEqual(g.step, 3)

    def test_balance(self):
        self.assertEqual(tilt(2 + 1, 3), 0)
        self.assertLess(tilt(2, 3), 0)
        self.assertGreater(tilt(4, 3), 0)

    def test_all_orders(self):
        for level in json.loads(
            Path(__file__).with_name("levels.json").read_text("utf8")
        ):
            for j, k in enumerate(("fruit", "mass", "price")):
                for target in level[k]:
                    self.assertTrue(possible(target, VALUES[j]))
