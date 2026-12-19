import itertools
import json
import unittest
from pathlib import Path

from .game import trace


class Light(unittest.TestCase):
    levels = json.loads(Path(__file__).with_name("levels.json").read_text("utf8"))

    def test_open_switch(self):
        self.assertFalse(trace(["hhhhR", "....b", "hhshL"])[1])
        self.assertTrue(trace(["hhhhR", "....b", "hhShL"])[1])
        self.assertFalse(trace(["hhhhR", "....h", "hhShL"])[1])

    def test_every_configuration(self):
        for rows in self.levels:
            self.assertFalse(trace(rows)[1])
            options = [
                ("1234" if t.isdigit() else {"_": "_H", "s": "sS"}.get(t, t))
                for t in "".join(rows)
            ]
            solved = 0
            for tiles in itertools.product(*options):
                board = [tiles[i : i + 5] for i in (0, 5, 10)]
                path, lit, end = trace(board)
                if end == (-1, 2):
                    self.assertIn((4, 1), path, "Możliwe zwarcie")
                    self.assertTrue(lit)
                if lit:
                    self.assertNotIn("s", tiles)
                    self.assertEqual(end, (-1, 2))
                    solved += 1
            self.assertEqual(solved, 1)
