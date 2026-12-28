import unittest
from traffic.signal_lab import Guard, audit, baseline, demand, run


class SignalTests(unittest.TestCase):
    def test_clearance_and_walk(self):
        for phase, duration in ((1, 3), (2, 2), (4, 3), (5, 2), (6, 7), (7, 25)):
            g = Guard(phase)
            for _ in range(duration):
                self.assertEqual(g.phase, phase)
                self.assertEqual(g.tick(1, True, False), "protected_interval")
            self.assertEqual(g.phase, (phase+1) % 8)
        self.assertTrue(audit([0]*8 + [1]*2 + [2]))
        self.assertTrue(audit([0]*21))
        self.assertTrue(audit([0]*7 + [1]))

    def test_priority_and_invalid(self):
        g = Guard(3, 6)
        self.assertEqual(g.tick(1, True, False), "minimum")
        self.assertEqual(g.tick(0, True, False), "emergency")
        self.assertEqual(g.phase, 4)
        g = Guard(0, 10)
        self.assertEqual(g.tick(1, True, False), "emergency")
        self.assertEqual(g.tick(-1, False, False), "invalid")
        self.assertEqual(g.phase, 0)

    def test_untrusted(self):
        for a in (0, 1, 99, None):
            trial = run(demand(10, (.1, .05, .1), 1200), lambda _: a)
            self.assertFalse(audit(trial.trace))
            self.assertTrue(trial.log)

    def test_fallback(self):
        calls = []
        def policy(obs):
            calls.append(obs)
            return baseline("fixed", obs)
        arrivals = demand(10, (.1, .05, .1), 600)
        trial = run(arrivals, policy, True)
        self.assertEqual(len(calls), 500)
        self.assertGreater(trial.result()["fallback"], 0)
        self.assertEqual(trial.trace, run(arrivals, policy).trace)

    def test_overload(self):
        r = run([(5, 3, 4)]*600, lambda obs: baseline("responsive", obs)).result()
        self.assertIn("motor_wait", r["violations"])
        self.assertEqual(sum(r["completed"])+sum(r["unfinished"]), 7200)


class EvidenceTests(unittest.TestCase):
    def test_paired_results(self):
        from pathlib import Path
        import json
        from traffic.signal_report import summary, render
        data = json.loads((Path(__file__).resolve().parents[1]/"docs/evidence/25-results.json").read_bytes())
        rows = summary(data)
        self.assertEqual([r["failed"] for r in rows], [0, 0, 5, 0, 0, 4])
        self.assertIn("PPO rejected", render(rows))
        data["rows"][1]["demand_sha"] = "changed"
        self.assertRaisesRegex(ValueError, "unpaired", summary, data)
