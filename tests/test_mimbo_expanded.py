import unittest
from random import Random
from memesis.mimbo.genome import DEFAULT, Genome
from memesis.mimbo.grammar import expanded_fresh, expanded_mutate


class ExpandedGenomeTests(unittest.TestCase):
    def test_persona_inherits_without_changing_classic_encoding(self):
        self.assertNotIn("persona", DEFAULT.to_dict())
        rng = Random(7)
        first = expanded_fresh(rng)
        second = expanded_mutate(first, rng, 3)
        child = first.cross(second, rng)
        self.assertIn(child.persona, (first.persona, second.persona))
        self.assertEqual(child, Genome.parse(child.to_dict()))
        self.assertGreater(first.distance(second), 0)

    def test_expanded_phenotypes_remain_fixed_width(self):
        rng = Random(1)
        for _ in range(100):
            g = expanded_fresh(rng)
            self.assertEqual(len(g.phenotype().splitlines()), 4)
            self.assertTrue(all(len(line) == len(g.phenotype().splitlines()[0])
                                for line in g.phenotype().splitlines()[:3]))
