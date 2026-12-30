import unittest
from datetime import datetime, timezone, timedelta
from scripts.x_autopublish import guard

class PublishingGuard(unittest.TestCase):
    def test_limits(self):
        stamp = datetime.now(timezone.utc)
        guard([], stamp, 48)
        with self.assertRaises(ValueError):
            guard([{"status":"reserved"}], stamp, 48)
        with self.assertRaises(ValueError):
            guard([{"status":"published","at":stamp.isoformat()}], stamp, 48)
        with self.assertRaises(ValueError):
            guard([{"status":"published","at":(stamp-timedelta(minutes=9)).isoformat()}], stamp, 48)
        guard([{"status":"published","at":(stamp-timedelta(minutes=10)).isoformat()}], stamp, 48)
        with self.assertRaises(ValueError):
            guard([{"status":"published","at":(stamp-timedelta(minutes=11+i)).isoformat()} for i in range(48)], stamp, 48)
        with self.assertRaises(ValueError):
            guard([{"status":"published","at":(stamp-timedelta(days=2)).isoformat()}]*500, stamp,48)
