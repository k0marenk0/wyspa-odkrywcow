import itertools
import unittest
from pathlib import Path
from unittest.mock import Mock

from .game import Game


class Shop(unittest.TestCase):
    def test_change(self):
        for i in range(17, 20):
            for pair in itertools.combinations(range(4), 2):
                game = Game(Mock(folder=Path(__file__).parent), None)
                game.i = i
                game.new()
                for item in pair:
                    game.action("item" + str(item))
                game.action("sum" + str(game.total))
                self.assertGreater(game.target, 0)
                for _ in range(game.target):
                    game.action("val1")
                game.action("ok")
                self.assertEqual(game.phase, "correct")
