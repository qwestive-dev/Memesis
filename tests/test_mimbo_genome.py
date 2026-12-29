import unittest
from random import Random
from memesis.mimbo.genome import Genome,DEFAULT
from memesis.mimbo.grammar import mutate,fresh

class MimboGenomeTests(unittest.TestCase):
    def test_roundtrip_identity(self):
        self.assertEqual(Genome.parse(DEFAULT.to_dict()),DEFAULT)
        self.assertIn("[___]",DEFAULT.phenotype())
        self.assertIn("|o o|",DEFAULT.phenotype())
    def test_reject_bad_trait(self):
        with self.assertRaises(ValueError):
            Genome.parse({**DEFAULT.to_dict(),"eyes":"evil"})
    def test_mutation_crossover(self):
        rng=Random(8)
        a=fresh(rng)
        b=mutate(a,rng)
        self.assertGreater(b.distance(a),0)
        self.assertLessEqual(b.distance(a),3)
        c=a.cross(b,rng)
        for key,value in c.to_dict().items():
            self.assertIn(value,(a.to_dict()[key],b.to_dict()[key]))
