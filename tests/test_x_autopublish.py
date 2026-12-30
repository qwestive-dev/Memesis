import unittest
from datetime import datetime, timezone, timedelta
from scripts.x_autopublish import guard

def published(stamp):
    return {"status":"published","at":stamp.isoformat()}

class PublishingGuard(unittest.TestCase):
    def test_daytime_and_limits(self):
        stamp = datetime(2026,12,30,17,0,tzinfo=timezone.utc)
        guard([], stamp, 104)
        for limit in (0,105):
            with self.assertRaises(ValueError): guard([],stamp,limit)
        with self.assertRaises(ValueError):
            guard([{"status":"reserved"}], stamp, 104)
        with self.assertRaises(ValueError):
            guard([published(stamp)], stamp, 104)
        with self.assertRaises(ValueError):
            guard([published(stamp-timedelta(minutes=7))], stamp, 104)
        guard([published(stamp-timedelta(minutes=9))], stamp, 104)
        with self.assertRaises(ValueError):
            guard([published(stamp-timedelta(minutes=10*(i+1))) for i in range(104)],stamp,104)
        with self.assertRaises(ValueError):
            guard([published(stamp-timedelta(days=2))]*500,stamp,104)

    def test_night_and_boundary(self):
        stamp=datetime(2026,12,31,3,7,tzinfo=timezone.utc) # 10:07pm EST
        with self.assertRaises(ValueError):
            guard([published(stamp-timedelta(minutes=20))],stamp,104)
        guard([published(stamp-timedelta(minutes=58))],stamp,104)
        stamp=datetime(2026,12,31,2,7,tzinfo=timezone.utc) # 9:07pm EST
        guard([published(stamp-timedelta(minutes=10))],stamp,104)
        stamp=datetime(2026,12,31,10,7,tzinfo=timezone.utc) # 5:07am EST
        guard([published(stamp-timedelta(minutes=60))],stamp,104)
