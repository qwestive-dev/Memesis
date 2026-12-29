import contextlib
import csv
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

    def test_inspect_generation_and_export_history(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as output:
            state = Path(tmp) / "state.json"
            self.assertEqual(main(["mimbo", "--state", str(state), "--generations", "4"]), 0)
            self.assertEqual(main(["mimbo-show", "--state", str(state), "--generation", "1"]), 0)
            self.assertIn("GEN 00001", output.getvalue())
            card = Path(tmp) / "first.svg"
            self.assertEqual(main(["mimbo-render", "--state", str(state), "--generation", "1", "--out", str(card)]), 0)
            self.assertIn("GEN 00001", card.read_text())
            path = Path(tmp) / "champions.csv"
            self.assertEqual(main(["mimbo-history", "--state", str(state), "--out", str(path)]), 0)
            with path.open() as stream:
                rows = list(csv.DictReader(stream))
            saved = load(state)["generations"]
            self.assertEqual([r["champion"] for r in rows], [g["champion"] for g in saved])
            self.assertEqual([r["generation"] for r in rows], ["1", "2", "3", "4"])
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["mimbo-show", "--state", str(state), "--generation", "5"]), 1)
                self.assertEqual(main(["mimbo-history", "--state", str(state), "--out", str(state)]), 1)
