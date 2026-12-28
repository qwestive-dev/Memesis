import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from memesis.cli import main
from memesis.state import load

class CLITests(unittest.TestCase):
    def test_resume_export_audit(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            state = Path(d)/"run.json"
            args = ["run","--state",str(state),"--generations","2"]
            self.assertEqual(main(args),0)
            self.assertEqual(main(args),0)
            self.assertEqual(len(load(state)["generations"]),4)
            self.assertEqual(main(["audit","--state",str(state)]),0)
            self.assertEqual(main(["export","--state",str(state),"--out",str(Path(d)/"winner.md")]),0)
