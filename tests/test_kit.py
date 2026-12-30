import copy
import unittest
from math import dist
from art.kit import config, generate, variant


class CornerTests(unittest.TestCase):
    def test_stable_override(self):
        d = config()
        saved = copy.deepcopy(d)
        a = generate(d)
        self.assertEqual(a, generate(d))
        self.assertEqual(saved, d)
        self.assertNotEqual(variant(d['id'], '1.2'), variant(d['id'], '2.2'))
        self.assertTrue(any(p.slot == 'iron' and p.group == '1.2' for p in a))
        self.assertFalse(any(p.slot == 'iron' and p.group == '3.4' for p in a))
        d['overrides']['1.2']['balcony'] = False
        self.assertEqual([p for p in a if p.group != '1.2'],
                         [p for p in generate(d) if p.group != '1.2'])

    def test_short_and_slanted_edges(self):
        for end, count in [((2.15, 0), 1), ((3, 4), 2), ((11, 10), 5)]:
            d = dict(config(), edge=[(0, 0), end], bays=count)
            for part in generate(d):
                self.assertLessEqual(part.center[0]+part.size[0]/2, dist(*d['edge'])+.0001)
        with self.assertRaises(ValueError):
            generate(dict(config(), bays=20))

    def test_open_threshold(self):
        d = config()
        pitch = dist(*d['edge'])/d['bays']
        for bay in d['shops']:
            x = int(bay)*pitch+.84
            base = d['ground'][0]+(int(bay)+.5)/d['bays']*(d['ground'][1]-d['ground'][0])
            for p in generate(d):
                if p.solid and abs(p.center[0]-x) < p.size[0]/2+.34 and -.4 < p.center[1] < 2:
                    self.assertTrue(p.center[2]-p.size[2]/2 > base+2 or p.center[2]+p.size[2]/2 <= base+.001)

    def test_greybox_doorways(self):
        import json
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from art.install import patch, ROOT
        with TemporaryDirectory() as tmp:
            output = Path(tmp)/'Corner'
            patch(ROOT/'Grey', output)
            tiles = [json.loads(path.read_bytes()) for path in output.glob('*.json')]
            self.assertEqual(len(tiles), 2)
            self.assertEqual(sum(len(t['signs']) for t in tiles), 2)
            self.assertEqual(sum(len(v) for t in tiles for v in t['instances'].values()), len(generate(config())))
            for key in ('cafe_counter_solid','books_counter_solid'):
                rows = [row for tile in tiles for row in tile['instances'].get(key,[])]
                self.assertEqual(len(rows),1)
                self.assertEqual(rows[0][-2:],[.66,.98])
            for t in tiles:
                self.assertAlmostEqual(t['yaw'], -1.8646, delta=.01)
            with self.assertRaises(FileExistsError):
                patch(ROOT/'Grey',output)

    def test_walk_to_both_counters_and_return(self):
        from shapely.geometry import LineString, box
        data = config()
        pitch = dist(*data['edge'])/data['bays']
        parts = generate(data)
        for bay,group in ((0,'cafe'),(4,'books')):
            counter, = [p for p in parts if p.group == group]
            x,y,z = counter.center
            floor = z-counter.size[2]/2
            door = bay*pitch+.84
            # Sweep the 34 cm capsule footprint from the street, turn inside,
            # then stop at the same 1.2 m station as the UE smoke probe.
            approach = LineString([(door,-.8),(door,1.45),(x,y-1.2)])
            sweep = approach.buffer(.34)
            sight = LineString([(x,y-1.2),(x,y)])
            for p in parts:
                if not p.solid:
                    continue
                u,v,w = p.center
                a,b,h = (m/2 for m in p.size)
                bounds = box(u-a,v-b,u+a,v+b)
                if w+h > floor+.001 and w-h < floor+1.92:
                    self.assertFalse(sweep.intersects(bounds),p)
                if w-h < floor+.76 < w+h:
                    self.assertEqual(sight.intersects(bounds),p==counter,p)

    def test_staff_stations_clear_the_authored_solid_furniture(self):
        from shapely.geometry import Point, box
        data = config()
        parts = generate(data)
        for group in ('cafe','books'):
            counter, = [p for p in parts if p.group == group]
            x,y,z = counter.center
            floor = z-counter.size[2]/2
            staff = Point(x+(-.55 if group=='cafe' else 0),y+.8).buffer(.30)
            for p in parts:
                if not p.solid:
                    continue
                u,v,w=p.center
                a,b,h=(value/2 for value in p.size)
                if w+h>floor+.01 and w-h<floor+1.76:
                    self.assertFalse(staff.intersects(box(u-a,v-b,u+a,v+b)),p)
