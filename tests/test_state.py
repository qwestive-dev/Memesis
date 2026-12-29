import tempfile
from pathlib import Path
import unittest
from memesis.state import new_state, save, load, match_config

class StateTests(unittest.TestCase):
    def test_save_load_and_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"nested"/"run.json"
            state = new_state("model", "unit-test", 3, 5)
            save(path, state)
            self.assertEqual(load(path), state)
            state["seed"] = 4
            save(path, state)
            self.assertEqual(load(path), state)
            self.assertEqual(list(path.parent.iterdir()), [path])
    def test_no_silent_mode_switch(self):
        with self.assertRaises(ValueError):
            match_config(new_state("model", "unit-test", 3, 5), new_state("model","x",3,5))
    def test_population_bounds(self):
        for bad in (2,13):
            with self.assertRaises(ValueError):
                new_state("model", "unit-test",1,bad)
