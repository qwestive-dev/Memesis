import tempfile
import unittest
from pathlib import Path

from memesis.mimbo.multiverse import multiverse


class MultiverseTests(unittest.TestCase):
    def test_three_worlds_and_recorded_champions(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = multiverse(Path(tmp), 42, 6)
            self.assertEqual(len(result["champions"]), 3)
            self.assertEqual([c["world"] for c in result["champions"]], [1, 2, 3])
            self.assertTrue((Path(tmp) / "champions.json").exists())
