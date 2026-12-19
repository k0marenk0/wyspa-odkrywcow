import json
import string
import unittest
from pathlib import Path


class English(unittest.TestCase):
    def test_all_letters(self):
        rows = json.loads(Path(__file__).with_name("levels.json").read_text())
        self.assertEqual(len(rows), 95)
        self.assertEqual(
            "".join(x[3] for x in rows[33:85]),
            string.ascii_uppercase + string.ascii_lowercase,
        )
        for _, voice, _, correct, choices in rows:
            self.assertIn(correct, choices)
            self.assertTrue(Path("assets/voice", voice + ".wav").exists())
