import copy
import json
import unittest
from pathlib import Path
from memesis.mimbo.pilot import audit_pilot

class PilotTests(unittest.TestCase):
    def test_recorded_assessments(self):
        path=Path(__file__).resolve().parents[1]/"examples/mimbo/pilot/assessments.json"
        data=json.loads(path.read_text())
        result=audit_pilot(data)
        self.assertEqual(result["rounds"],4)
        self.assertEqual(result["evaluations"],16)
        self.assertEqual(result["winner"],"p04-b")
        corrupt=copy.deepcopy(data)
        corrupt["rounds"][0]["candidates"][0]["total"]=10
        with self.assertRaises(ValueError):
            audit_pilot(corrupt)
