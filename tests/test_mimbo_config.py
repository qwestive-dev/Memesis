import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from memesis.cli import main
from memesis.state import load


class ConfigTests(unittest.TestCase):
    def test_cli_overrides_json(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as output:
            root = Path(tmp)
            config = root / "run.json"
            checkpoint = root / "state.json"
            config.write_text(json.dumps({"state": str(checkpoint), "strategy": "adaptive",
                                          "gene_pool": "expanded", "generations": 5, "dashboard": True}))
            self.assertEqual(main(["mimbo", "--config", str(config), "--generations", "2"]), 0)
            self.assertEqual(len(load(checkpoint)["generations"]), 2)
            self.assertIn("GEN 00002", output.getvalue())
            self.assertNotIn("\033", output.getvalue())
