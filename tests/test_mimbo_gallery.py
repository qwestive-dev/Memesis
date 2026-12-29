import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.gallery import gallery_svg, sample_generations


class GalleryTests(unittest.TestCase):
    def test_even_selection_and_short_history(self):
        self.assertEqual(sample_generations(100, 6), [1, 20, 40, 60, 80, 100])
        self.assertEqual(sample_generations(3, 6), [1, 2, 3])
        self.assertEqual(sample_generations(12, 1), [12])
        for total, count in ((0, 6), (12, 0), (12, 13)):
            with self.assertRaises(ValueError):
                sample_generations(total, count)

    def test_svg_uses_recorded_captions_and_escapes_text(self):
        state = next_generation(new_experiment())
        generation = state["generations"][0]
        champion = next(c for c in generation["candidates"] if c["id"] == generation["champion"])
        champion["genome"]["punchline"] = "Mimbo says <hello> & goodbye."
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gallery.svg"
            gallery_svg(state, out)
            source = out.read_text()
            self.assertIn("gen 001", source)
            self.assertIn("&lt;hello&gt; &amp; goodbye", source)
            self.assertIn("HEURISTIC SEARCH", source)
            ElementTree.parse(out)
