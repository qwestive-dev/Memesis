import unittest
from memesis.metrics import normalized_caption, diversity, metrics
from memesis.state import new_state

class MetricsTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalized_caption("HELLO,  World!"), "hello world")
    def test_duplicate_detection(self):
        self.assertEqual(diversity({"memes":[{"caption":"Hi!"},{"caption":"hi"},{"caption":"bye"}]}),2/3)
    def test_empty_metrics(self):
        self.assertEqual(metrics(new_state("model", "unit-test",42,5))["created"],0)
