import unittest

from traffic.planning import Scenario, Edit, EFFECTS, allocate, LANE


class Planning(unittest.TestCase):
    def test_stack(self):
        base = Scenario("network")
        changes = [Edit("close_lane", LANE, 1), Edit("shift", "arago", 30)]
        points = [[10, 20], [30, 40]]
        for kind in EFFECTS:
            if kind not in ("close_lane", "shift"):
                changes.append(Edit(kind, "proposal", 2, points if kind in
                                    ("cycle_lane", "pedestrianize", "road") else points[:1]))
        s = base
        for e in changes:
            s = s.apply(e)
        before = s.key()
        points[0][0] = 777
        self.assertEqual(s.key(), before)
        self.assertNotEqual(before, base.key())
        for e in changes:
            s = s.undo()
        self.assertEqual(s.key(), base.key())
        self.assertEqual(s, base)
        self.assertRaises(ValueError, s.undo)

    def test_invalid(self):
        for args in [("close_lane", "unknown", 1), ("road", "x", 1, [(1, 1)]),
                     ("bus", "y", 1, [(0, float("nan"))]), ("shift", "arago", 101)]:
            self.assertRaises(ValueError, Edit, *args)
        e = Edit("shift", "arago", 30)
        self.assertRaises(ValueError, Scenario("x").apply(e).apply, e)

    def test_apportion(self):
        for n in range(101):
            plans = allocate(n)
            self.assertEqual(sum(len(p["selected"]) for p in plans.values()), (n*9+50)//100)
            for plan in plans.values():
                self.assertTrue(set(plan["selected"]) <= set(plan["eligible"]))
                self.assertFalse(set(plan["selected"]) & set(plan["unmatched"]))
        self.assertEqual(allocate(30), allocate(30))

    def test_paired_evidence(self):
        from pathlib import Path
        import json
        from traffic.run import ledger
        from traffic.experiment import SEEDS
        report = json.loads(Path("docs/evidence/26-planning.json").read_bytes())
        ref = json.loads(Path("docs/evidence/16-pairs.json").read_bytes())
        base = report["scenarios"][0]["key"]
        for i, (s, n) in enumerate(zip(report["scenarios"], (0, 30, 60), strict=True)):
            self.assertEqual(s["undo"], base)
            self.assertEqual(s["key"], Scenario(base, [Edit("shift", "arago", n)] if n else []).key())
            for j, (arm, seed) in enumerate(zip(s["arms"], SEEDS, strict=True)):
                plan = allocate(n)[seed]
                self.assertEqual(s["assignments"][str(seed)], plan)
                self.assertEqual(arm["seed"], seed)
                modes = {t["id"]: t["kind"] for t in ledger(19, seed)["trips"]}
                modes.update(dict.fromkeys(plan["selected"], "bike"))
                self.assertEqual(arm["modes"], modes)
                self.assertEqual(set(arm["journey_s"]), set(modes))
                self.assertEqual(arm["completed"], 24)
                self.assertEqual(arm["teleported"], 0)
                if not i:
                    for field in ("median_time_s", "mean_wait_s", "queue_p95_m"):
                        self.assertEqual(arm[field], ref["pairs"][j]["baseline"][field])
