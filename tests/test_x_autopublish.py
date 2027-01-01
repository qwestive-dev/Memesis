import unittest
from datetime import datetime, timezone, timedelta
from scripts.x_autopublish import guard
def published(stamp):
    return {"status":"published","at":stamp.isoformat()}

class PublishingGuard(unittest.TestCase):
    def test_limits(self):
        stamp = datetime(2026,12,30,17,0,tzinfo=timezone.utc)
        guard([], stamp, 240)
        for limit in (0,241):
            with self.assertRaises(ValueError): guard([],stamp,limit)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            guard([{"status":"reserved"}], stamp, 240)
        with self.assertRaisesRegex(ValueError, "interval"):
            guard([published(stamp-timedelta(minutes=3))], stamp, 240)
        guard([published(stamp-timedelta(minutes=5))], stamp, 240)
        with self.assertRaisesRegex(ValueError, "Rolling daily"):
            guard([published(stamp-timedelta(minutes=5*(i+1))) for i in range(240)],stamp,240)
        guard([published(stamp-timedelta(days=2))]*500,stamp,240)

    def test_round_the_clock_schedule(self):
        # Midnight in Eastern time has no special quiet-hour restriction.
        start=datetime(2026,12,31,3,0,tzinfo=timezone.utc)
        ledger=[]
        for hour in range(24):
            for minute in (0,6,12,18,24,30,36,42,48,54):
                stamp=start+timedelta(hours=hour,minutes=minute)
                guard(ledger,stamp,240)
                ledger.append(published(stamp))
        self.assertEqual(len(ledger),240)

    def test_hourly_cap(self):
        stamp=datetime(2026,12,31,3,59,tzinfo=timezone.utc)
        ledger=[published(stamp-timedelta(minutes=5*(i+1))) for i in range(10)]
        with self.assertRaisesRegex(ValueError,"Hourly post limit"):
            guard(ledger,stamp,240)
        guard(ledger,stamp+timedelta(minutes=1),240)
