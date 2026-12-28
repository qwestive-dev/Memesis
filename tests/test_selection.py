import unittest
from memesis.types import Meme, Evaluation, WEIGHTS
from memesis.selection import blind, rank

class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.population = [Meme("ancestor", 1, "one", "p", "f"), Meme("offspring", 3, "two", "p", "f", ("ancestor",))]
    def test_blinding(self):
        batch, mapping = blind(self.population, 7)
        self.assertEqual(set(mapping.values()), {"ancestor","offspring"})
        self.assertEqual(batch, blind(self.population, 7)[0])
        for c in batch:
            self.assertEqual(set(c), {"id","content"})
            self.assertEqual(set(c["content"]), {"caption","premise","format"})
    def test_tie_and_cover(self):
        same = Evaluation(dict.fromkeys(WEIGHTS, 5), "fixture")
        self.assertEqual(rank(self.population, {"offspring":same,"ancestor":same})[0].id, "ancestor")
        with self.assertRaises(ValueError):
            rank(self.population, {"offspring":same})
