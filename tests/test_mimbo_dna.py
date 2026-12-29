import copy
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

from memesis.mimbo.dna import barcode_bits, dna_index, dna_profile, genome_fingerprint
from memesis.mimbo.dna_card import dna_svg
from memesis.mimbo.engine import new_experiment, next_generation, record
from memesis.mimbo.genome import DEFAULT, Genome
from memesis.mimbo.islands import evolve_islands
from memesis.mimbo.policy import Policy


class DnaTests(unittest.TestCase):
    def test_fingerprint_is_content_addressed(self):
        raw = DEFAULT.to_dict()
        reversed_fields = dict(reversed(list(raw.items())))
        reversed_fields["persona"] = None
        digest = genome_fingerprint(DEFAULT)
        self.assertEqual(digest, genome_fingerprint(Genome.parse(reversed_fields)))
        self.assertNotEqual(digest, genome_fingerprint(replace(DEFAULT, mouth="_u_")))
        self.assertNotEqual(digest, genome_fingerprint(replace(DEFAULT, persona="deadpan")))
        self.assertEqual(len(digest), 64)
        self.assertEqual(int(barcode_bits(digest), 2), int(digest[:32], 16))
        with self.assertRaises(ValueError):
            barcode_bits("not a digest")

    def test_clone_has_new_birth_identity(self):
        state = next_generation(new_experiment(42, 4))
        generation = state["generations"][0]
        clone = record(DEFAULT, 1, 1, "fresh")
        generation["candidates"][1] = clone
        # Avoid relying on a score computed for the replaced candidate.
        generation["champion"] = generation["candidates"][0]["id"]
        index = dna_index(state)
        first, second = index["records"][:2]
        self.assertEqual(first["genome_id"], second["genome_id"])
        self.assertNotEqual(first["birth_id"], second["birth_id"])

    def test_resume_preserves_prior_identities_and_parents(self):
        state = new_experiment(12, policy=Policy("adaptive", "expanded"))
        for _ in range(5):
            state = next_generation(state)
        before = dna_index(state)
        resumed = next_generation(json.loads(json.dumps(state)))
        after = dna_index(resumed)
        self.assertEqual(before["records"], after["records"][:before["births"]])
        self.assertEqual(after["births"], 43)
        self.assertEqual(len({r["birth_id"] for r in after["records"]}), 43)
        by_id = {r["id"]: r for r in after["records"]}
        for row in after["records"]:
            for parent in row["parents"]:
                source = by_id[parent["id"]]
                self.assertEqual(source["birth_id"], parent["birth_id"])
                self.assertEqual(set(parent["changed_genes"]),
                                 {k for k in row["genome"] if row["genome"][k] != source["genome"][k]})
        profile = dna_profile(after)
        self.assertEqual(profile["ancestor_count"], len(profile["ancestors"]))
        with self.assertRaises(ValueError):
            dna_profile(after, "not a candidate")

    def test_migration_preserves_genome_not_birth(self):
        states = evolve_islands(42, 3, 6, 8, 5)
        indices = [dna_index(state) for state in states]
        by_id = [{r["id"]: r for r in index["records"]} for index in indices]
        migrants = [r for index in indices for r in index["records"] if "migration" in r]
        self.assertTrue(migrants)
        for row in migrants:
            origin = row["migration"]
            donor = by_id[origin["source_island"]][origin["source_id"]]
            self.assertEqual(row["genome_id"], donor["genome_id"])
            self.assertNotEqual(row["birth_id"], donor["birth_id"])

    def test_card_and_empty_history(self):
        index = dna_index(next_generation(new_experiment()))
        profile = copy.deepcopy(dna_profile(index))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "card.svg"
            dna_svg(profile, path)
            ElementTree.parse(path)
            self.assertIn(profile["candidate"]["genome_id"], path.read_text())
        with self.assertRaises(ValueError):
            dna_profile(dna_index(new_experiment()))
