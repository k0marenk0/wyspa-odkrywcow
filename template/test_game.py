import json
import unittest
from pathlib import Path


class Levels(unittest.TestCase):
    def test_positions(self):
        for x in json.loads(Path(__file__).with_name("levels.json").read_text("utf8")):
            self.assertIn(x, [0, 1, 2])
