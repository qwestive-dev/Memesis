import unittest

from memesis.mimbo.diversity import diversity_profile
from memesis.mimbo.engine import new_experiment, next_generation
from memesis.mimbo.policy import Policy


class DiversityTests(unittest.TestCase):
    def test_birth_and_champion_denominators(self):
        state = new_experiment(31, 6, policy=Policy("adaptive", "expanded"))
        for _ in range(5):
            state = next_generation(state)
        profile = diversity_profile(state)
        self.assertEqual(profile["birth_observations"], 26)
        self.assertEqual(profile["champion_round_observations"], 5)
        for trait in profile["traits"].values():
            self.assertEqual(sum(trait["births"].values()), 26)
            self.assertEqual(sum(trait["champion_rounds"].values()), 5)
        for row in profile["timeline"]:
            self.assertEqual(row["distinct_genomes"], 6)
            self.assertTrue(0 <= row["mean_pairwise_gene_distance"] <= 6)

    def test_empty_experiment(self):
        profile = diversity_profile(new_experiment())
        self.assertEqual(profile["timeline"], [])
        self.assertIsNone(profile["mean_pairwise_gene_distance"])

    def test_classic_persona_is_counted_as_absent(self):
        profile = diversity_profile(next_generation(new_experiment(31, 4)))
        self.assertEqual(profile["traits"]["persona"]["births"], {"(none)": 4})
        self.assertEqual(profile["traits"]["persona"]["champion_rounds"], {"(none)": 1})
