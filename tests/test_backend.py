import unittest
from memesis.backend import validate_candidates

class CandidateValidationTests(unittest.TestCase):
    def test_valid(self):
        raw = [{"caption": " meme ", "premise": " visual ", "format": "text", "extra": 1}]
        self.assertEqual(validate_candidates(raw, 1), [{"caption":"meme","premise":"visual","format":"text"}])
    def test_reject_count(self):
        with self.assertRaises(ValueError):
            validate_candidates([], 1)
    def test_reject_invalid(self):
        for bad in (None, {}, [{"caption":"", "premise":"visual", "format":"text"}], ["bad"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_candidates(bad, 1)
