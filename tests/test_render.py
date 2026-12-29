import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from memesis.evolution import evolve
from memesis.state import new_state
from caption_stub import CaptionStub
from memesis.render import render_svg
from memesis.terminal import dashboard

class RenderTests(unittest.TestCase):
    def test_render_is_valid_xml_and_labeled(self):
        state = evolve(new_state("model", "unit-test",42,5),CaptionStub())
        g=state["generations"][-1]
        winner=next(m for m in g["memes"] if m["id"]==g["champion"])
        winner["caption"]="<script>not code</script> & test"
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"meme.svg"
            render_svg(state,path)
            ET.parse(path)
            self.assertIn("MODEL RUN / AI ESTIMATE",path.read_text())
            self.assertNotIn("<script>",path.read_text())
    def test_terminal(self):
        state=evolve(new_state("model", "unit-test",42,5),CaptionStub())
        text=dashboard(state)
        self.assertIn("MODEL",text)
        self.assertIn("CURRENT POPULATION",text)
        self.assertIn("FITNESS VECTOR",text)
