import unittest
from itertools import combinations
from math import dist
from simulation.routines import Plaza, TILES, encode, run


class RoutineTests(unittest.TestCase):
    def test_replay(self):
        agents,frames,log = run(60)
        self.assertEqual(encode(frames),(TILES.parent/'Plaza.uxpeople').read_bytes())
        self.assertTrue(all(p.state=='finished' for p in agents))
        self.assertTrue(any(row[2]=='photography' for row in log))
        self.assertTrue(any(row[4]=='yield' for frame in frames for row in frame))
        for frame in frames:
            for a,b in combinations(frame,2):
                self.assertGreaterEqual(dist(a[1:3],b[1:3]),.69)
                if (a[0],b[0])==(3,4):
                    self.assertLessEqual(dist(a[1:3],b[1:3]),2.4)

    def test_closure_and_weather(self):
        grid = Plaza()
        route = grid.path((-10.,0.),(-18.,0.))
        self.assertTrue(route)
        grid.blocked.add(route[len(route)//2])
        detour = grid.path(route[0],route[-1])
        self.assertTrue(detour)
        self.assertTrue(grid.blocked.isdisjoint(detour))
        crowd,_,log = run(60,rain=11)
        self.assertTrue(all(p.state=='finished' for p in crowd))
        self.assertEqual(sum(row[2]=='shelter' for row in log),2)
