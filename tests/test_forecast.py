from datetime import datetime, timedelta, timezone
import unittest

from traffic.forecast import DAY, STEP, HORIZONS, features, predict, season, split, windows, evaluate


class Forecast(unittest.TestCase):
    def setUp(self):
        self.lock = datetime(2026, 6, 12, tzinfo=timezone.utc)
        self.data = {self.lock + STEP*i: 1 + i % 5 for i in range(-900, 80)}

    def test_purge_and_future(self):
        for h in HORIZONS:
            x = features(self.data, self.lock, h)
            train, test = split(self.data, self.lock, self.lock+DAY, h)
            self.assertEqual(len(train), 900-12-h//5)
            self.assertEqual(test[0], self.lock)
            changed = {t: (5 if t >= self.lock else v) for t, v in self.data.items()}
            self.assertEqual(train, split(changed, self.lock, self.lock+DAY, h)[0])
            changed[self.lock] = self.data[self.lock]
            self.assertEqual(x, features(changed, self.lock, h))

    def test_gaps_and_closures(self):
        self.data.pop(self.lock-STEP)
        self.assertEqual(predict(object(), self.data, self.lock, 15), (1, "persistence", None))
        for invalid in (0, 6, None):
            self.data[self.lock] = invalid
            self.assertEqual(predict(None, self.data, self.lock, 15)[1], "unavailable")

    def test_madrid_season(self):
        t = datetime(2026, 4, 1, tzinfo=timezone.utc)
        self.assertEqual(season({t: 1, t-7*DAY+15*STEP: 4}, t, 15), 4)
        self.assertEqual(season({t: 1}, t, 15), 1)

    def test_periods(self):
        self.assertRaises(ValueError, list, windows(self.lock.replace(tzinfo=None)))
        self.assertEqual([s for _, s, _ in windows(self.lock)],
                         [self.lock-2*DAY, self.lock-DAY, self.lock])

    def test_blind_and_reviewed(self):
        self.assertIsNone(evaluate({}, self.lock)["review"])
        result = evaluate(self.data, self.lock, {self.lock+3*STEP: True}, {self.lock: False})
        self.assertEqual(result["review"]["n"], 1)
        self.assertEqual(result["results"][-3]["slices"]["wet"]["n"], 1)
        self.assertEqual(len(result["results"]), 9)
        self.assertTrue(all(r["origin"] < r["target"] for r in result["predictions"]))
