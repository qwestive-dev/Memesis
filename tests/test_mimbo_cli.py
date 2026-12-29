import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree
from memesis.cli import main
from memesis.state import load

class MimboCLITests(unittest.TestCase):
    def test_run_resume_and_export(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            path=Path(tmp)/"state.json"
            args=["mimbo","--state",str(path),"--generations","3"]
            self.assertEqual(main(args),0)
            self.assertEqual(main(args),0)
            self.assertEqual(len(load(path)["generations"]),6)
            self.assertEqual(main(["mimbo-audit","--state",str(path)]),0)
            out=Path(tmp)/"card.svg"
            self.assertEqual(main(["mimbo-render","--state",str(path),"--out",str(out)]),0)
            self.assertIn("HEURISTIC SEARCH",out.read_text())
            ElementTree.parse(out)
