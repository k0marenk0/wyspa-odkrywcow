import hashlib
import json
import unittest
from pathlib import Path


class Pages(unittest.TestCase):
    def test_unique_legacy(self):
        self.assertEqual(
            len(
                {
                    hashlib.sha256(p.read_bytes()).digest()
                    for p in (Path(__file__).parent / "assets").glob("page*.png")
                }
            ),
            36,
        )

    def test_new_collection(self):
        folder = Path(__file__).parent
        names = json.loads((folder / "sheets.json").read_text())
        self.assertEqual(len(names), 20)
        self.assertEqual(len(set(names)), 20)
        sheets = [
            (folder / "assets" / f"new{i}.png").read_bytes() for i in range(len(names))
        ]
        self.assertEqual(len(set(sheets)), 20)
