import unittest

from scripts.social_receipts import public_receipts


class ReceiptExportTests(unittest.TestCase):
    def test_only_accepted_unique_public_posts(self):
        rows = [
            {"status": "reserved", "post_id": "12", "at": "2027-01-01T12:00:00Z"},
            {"status": "uncertain", "post_id": "22", "at": "2027-01-01T12:01:00Z"},
            {"status": "published", "post_id": "1", "at": "2027-01-01T12:01:00Z"},
            {"status": "published", "post_id": "2", "at": "2027-01-01T12:02:00Z"},
            {"status": "published", "post_id": "1", "at": "2027-01-01T12:03:00Z"},
            {"status": "published", "post_id": "../private", "at": "2027-01-01T12:04:00Z"},
        ]
        result = public_receipts(rows)
        self.assertEqual([row["post_id"] for row in result], ["1", "2"])
        self.assertEqual(result[0]["url"], "https://x.com/mimboai/status/1")

    def test_usage_distinguishes_unavailable_from_reported(self):
        usage = {"requests": 2, "responses_with_usage": 1, "prompt_tokens": 50, "completion_tokens": 10}
        rows = [{"status": "published", "post_id": "1", "at": "2027-01-01T12:00:00Z", "usage": usage}]
        export = public_receipts(rows)[0]
        self.assertEqual(export["generation_usage"], usage)
        self.assertIsNone(export["review_usage"])

    def test_invalid_timestamp_and_limit(self):
        rows = [{"status": "published", "post_id": "1", "at": "2027-01-01T12:00:00"},
                {"status": "published", "post_id": "2", "at": "2027-01-01T11:59:00Z"}]
        self.assertEqual(len(public_receipts(rows, 1)), 1)
        with self.assertRaises(ValueError):
            public_receipts(rows, 0)


if __name__ == "__main__":
    unittest.main()
