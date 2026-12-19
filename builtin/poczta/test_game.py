import json
import unittest
from pathlib import Path
from unittest.mock import Mock

from .game import Game, locate, route, water


class River(unittest.TestCase):
    levels = json.loads(Path(__file__).with_name("levels.json").read_text("utf8"))

    def test_words(self):
        self.assertEqual(
            [x["parts"] for x in self.levels],
            [["SO", "WA"], ["LI", "SEK"], ["KO", "TEK"]] * 2,
        )
        for x in self.levels:
            self.assertEqual("".join(x["parts"]).lower(), x["name"])

    def test_paths(self):
        for data in self.levels:
            start = locate(data, "A")
            path = route(data, start)
            self.assertIn(locate(data, "B"), path)
            self.assertEqual(path[-1], locate(data, data["name"][0].upper()))
            for pt in path:
                self.assertTrue(water(data, pt))
                self.assertEqual(abs(start[0] - pt[0]) + abs(start[1] - pt[1]), 1)
                start = pt

    def test_shoal_and_log(self):
        ctx = Mock(folder=Path(__file__).parent)
        ctx.option.return_value = False
        g = Game(ctx, None)
        g.phase = "sail"
        start = g.pos
        g.direction(-1, 0)
        g.update(0.1)
        self.assertEqual(g.pos, start)
        g.pos = locate(g.data, "B")
        g.action("right")
        g.update(0.1)
        self.assertEqual(g.pos, locate(g.data, "B"))
        g.clock = 2
        g.action("right")
        g.update(0.1)
        self.assertEqual(g.pos, locate(g.data, "~"))
