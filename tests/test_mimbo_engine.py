import unittest
from memesis.mimbo.engine import new_experiment,next_generation
from memesis.mimbo.audit import audit
from memesis.mimbo.genome import Genome
from memesis.mimbo.fitness import evaluate

class MimboEngineTests(unittest.TestCase):
    def test_replicable_genetic_search(self):
        state=new_experiment(9,8)
        for _ in range(30):
            state=next_generation(state)
        self.assertEqual(audit(state),[])
        self.assertEqual(len(state["generations"]),30)
        self.assertTrue(any(c["parents"] for g in state["generations"] for c in g["candidates"]))
        self.assertGreater(len({c["ascii"] for g in state["generations"] for c in g["candidates"]}),8)
        self.assertEqual(next_generation(new_experiment(9,8)),next_generation(new_experiment(9,8)))
    def test_fitness_reacts_to_content(self):
        state=next_generation(new_experiment())
        g=Genome.parse(state["generations"][0]["candidates"][0]["genome"])
        self.assertGreater(evaluate(g,[])["score"],evaluate(g,[g.text()])["score"])
    def test_audit_tampering(self):
        state=next_generation(new_experiment())
        state["generations"][0]["candidates"][0]["ascii"]="tampered"
        self.assertTrue(audit(state))
