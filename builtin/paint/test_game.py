import hashlib
import unittest
from pathlib import Path


class Pages(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(
            len(
                {
                    hashlib.sha256(p.read_bytes()).digest()
                    for p in (Path(__file__).parent / "assets").glob("page*.png")
                }
            ),
            36,
        )
