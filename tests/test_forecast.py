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


class InputTests(unittest.TestCase):
    def test_review_fields(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from traffic.forecast_trial import annotations
        with TemporaryDirectory() as folder:
            csv = Path(folder)/"tags.csv"
            row = "slot,segment,rain,anomaly,reviewer\n2026-01-01T01:00:00+01:00,1,,0,"
            csv.write_text(row)
            with self.assertRaises(ValueError):
                annotations(csv, 1)
            csv.write_text(row+"reviewer")
            rain, labels = annotations(csv, 1)
            self.assertEqual(rain, {})
            self.assertEqual(labels, {datetime(2026, 1, 1, tzinfo=timezone.utc): False})

    def test_audit_gate(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json
        from traffic.forecast_trial import observed, digest
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root/"snapshot"
            path.write_text("1#20260612120000#2#5\n")
            meta = dict(states=[digest(path)], start="2026-06-01T00:00:00Z",
                        end="2026-06-14T00:00:00Z", review="source", revisions={})
            (root/"summary.json").write_text(json.dumps(dict(manifest=meta)))
            decision = dict(edges=["a"], reason="fixture")
            (root/"review.json").write_text(json.dumps(dict(decisions={"1": decision}, revisions={})))
            args = root, [path], 1, datetime(2026, 6, 12, tzinfo=timezone.utc), None
            for state in ("candidate", "reviewed"):
                row = dict(state=state, edges=["a"], review=decision)
                (root/"links.json").write_text(json.dumps({"1": row}))
                if state == "candidate":
                    self.assertRaisesRegex(ValueError, "approved", observed, *args)
                else:
                    self.assertEqual(list(observed(*args)[0].values()), [2])
            path.write_text("")
            self.assertRaisesRegex(ValueError, "differ", observed, *args)
