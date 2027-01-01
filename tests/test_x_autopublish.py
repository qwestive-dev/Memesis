import unittest
from datetime import datetime, timezone, timedelta
from scripts.x_autopublish import guard
def published(stamp):
    return {"status":"published","at":stamp.isoformat()}

class PublishingGuard(unittest.TestCase):
    def test_limits(self):
        stamp = datetime(2026,12,30,17,0,tzinfo=timezone.utc)
        guard([], stamp, 216)
        for limit in (0,217):
            with self.assertRaises(ValueError): guard([],stamp,limit)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            guard([{"status":"reserved"}], stamp, 216)
        with self.assertRaisesRegex(ValueError, "interval"):
            guard([published(stamp-timedelta(minutes=3))], stamp, 216)
        guard([published(stamp-timedelta(minutes=5))], stamp, 216)
        with self.assertRaisesRegex(ValueError, "Rolling daily"):
            guard([published(stamp-timedelta(minutes=6*(i+1))) for i in range(216)],stamp,216)
        guard([published(stamp-timedelta(days=2))]*500,stamp,216)

    def test_round_the_clock_schedule(self):
        # Midnight in Eastern time has no special quiet-hour restriction.
        start=datetime(2026,12,31,3,0,tzinfo=timezone.utc)
        ledger=[]
        for hour in range(24):
            for minute in (0,7,13,20,27,33,40,47,53):
                stamp=start+timedelta(hours=hour,minutes=minute)
                guard(ledger,stamp,216)
                ledger.append(published(stamp))
        self.assertEqual(len(ledger),216)

    def test_hourly_cap(self):
        stamp=datetime(2026,12,31,3,59,tzinfo=timezone.utc)
        ledger=[published(stamp-timedelta(minutes=6*(i+1))) for i in range(9)]
        with self.assertRaisesRegex(ValueError,"Hourly post limit"):
            guard(ledger,stamp,216)
        guard(ledger,stamp+timedelta(minutes=1),216)
