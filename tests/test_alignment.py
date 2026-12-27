import unittest
import numpy as np
from geospatial.alignment import match


class Matching(unittest.TestCase):
    def test_shift(self):
        a = np.random.default_rng(22).integers(0,255,(80,80))
        self.assertEqual(match(a,np.roll(a,(3,-4),(0,1)),40,40)[:2],(-4,3))

    def test_blank(self):
        a = np.zeros((80,80))
        with self.assertRaises(ValueError):
            match(a,a,40,40)
