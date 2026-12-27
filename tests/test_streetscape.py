import json
from pathlib import Path
import unittest
from shapely import Point, LineString
from simulation.frame import local
from simulation.streetscape import RADII, join


class PlacementTests(unittest.TestCase):
    def test_uncertain_species(self):
        trees = {'a':Point(0,0),'b':Point(1,0),'c':Point(5,5)}
        data = {'one':(Point(.5,0),'A'),'two':(Point(5.1,5),'B')}
        self.assertEqual(join(trees,data),{'a':None,'b':None,'c':'two'})
        data['other'] = (Point(5.2,5),'C')
        self.assertIsNone(join(trees,data)['c'])

    def test_walk_and_overlap(self):
        rows = json.loads(Path('art/placements.json').read_bytes())['rows']
        self.assertEqual(len(rows),308)
        geo = json.loads(Path('geospatial/pilot.geojson').read_bytes())
        coords = next(f for f in geo['features'] if f['id']=='walk')['geometry']['coordinates']
        line = LineString([local(*p,0)[:2] for p in coords])
        accepted = []
        for item in rows:
            if item['exclude']:
                continue
            p = Point(item['enu'][:2])
            r = RADII[item['kind']]
            self.assertGreaterEqual(p.distance(line),1+r-.0002)
            self.assertFalse(any(p.distance(q)<r+radius-.0002 for q,radius in accepted))
            accepted.append((p,r))
        self.assertEqual(len(accepted),302)
