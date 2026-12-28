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
