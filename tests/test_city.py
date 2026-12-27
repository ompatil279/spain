import unittest
from shapely.geometry import LineString,box
from geospatial.city import feature_hash
from geospatial.elevation import Cloud
import numpy as np


class City(unittest.TestCase):
    def test_hash(self):
        first = {"a":{"geometry":box(0,0,1,1)},"b":{"geometry":LineString([(0,0),(1,2)])}}
        self.assertEqual(feature_hash(first),feature_hash(dict(reversed(first.items()))))
        second = {"a":first["a"],"b":{"geometry":first["b"]["geometry"].reverse()}}
        self.assertNotEqual(feature_hash(first),feature_hash(second))

    def test_narrow_and_distant(self):
        cloud = Cloud(np.array([[-10,1,10,2]]*20+[[1,1,21,6]]*30,dtype=float))
        with np.errstate(all="raise"):
            empty = cloud.building(box(0,0,.2,1))
        self.assertIsNone(empty["roof_m"])
        data = cloud.building(box(0,0,3,3))
        self.assertEqual((data["ground_radius_m"],data["confidence"]),(18,"low"))
