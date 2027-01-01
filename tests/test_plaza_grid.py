import unittest
from simulation.plaza_grid import HEADER, render
from simulation.routines import Plaza


class WalkingGrid(unittest.TestCase):
    def test_matches_pilot_hazards(self):
        header = render()
        self.assertEqual(header, HEADER.read_text(encoding='ascii'))
        grid = [line.split('"')[1] for line in header.splitlines() if '"' in line]
        self.assertEqual(len(grid), 81)
        free = Plaza().free
        for j in range(0, 81, 2):
            self.assertEqual(len(grid[j]), 91)
            for i in range(0, 91, 2):
                if grid[j][i] == '.':
                    self.assertIn((-24+i/4, -10+j/4), free)
        self.assertTrue(any('#' in line for line in grid))
