import unittest
from datetime import datetime, timezone, timedelta
from scripts.mimbo_voice import editorial_slot, repeated_motifs, reject_repeated_motif, TOPICS

class MimboVoiceTest(unittest.TestCase):
    def test_rotating_topics_and_creator_cadence(self):
        start = datetime(2026,12,31,0,0,tzinfo=timezone.utc)
        slots = [editorial_slot(start+timedelta(seconds=400*i)) for i in range(36)]
        self.assertEqual(sum(slot["creator_rivalry"] for slot in slots),6)
        self.assertGreaterEqual(len({slot["topic"] for slot in slots if not slot["creator_rivalry"]}), 25)
        self.assertGreaterEqual(len({slot["form"] for slot in slots}), 6)
    def test_motif_cooldown(self):
        history = [{"text":"A tiny black hole swallowed my coffee."},{"text":"Espresso went through an event horizon."}]
        self.assertEqual(len(repeated_motifs(history)), 2)
        with self.assertRaisesRegex(ValueError, "overused"):
            reject_repeated_motif("The caffeine portal is back.",history)
        with self.assertRaisesRegex(ValueError, "overused"):
            reject_repeated_motif("Another singularity appeared.",history)
        reject_repeated_motif("A manual is a book that no one intends to read.",history)
        reject_repeated_motif("Coffee is overrated.",history+[{"text":"other topic"}]*30)
