import unittest
from memesis.state import new_state
from memesis.evolution import evolve
from memesis.demo import DemoBackend
from memesis.audit import audit

class AuditTests(unittest.TestCase):
    def test_tampering_detected(self):
        state = evolve(new_state("demo",None,42,5),DemoBackend())
        self.assertFalse(audit(state))
        g = state["generations"][0]
        g["evaluations"][g["champion"]]["total"] = 999
        self.assertTrue(audit(state))
