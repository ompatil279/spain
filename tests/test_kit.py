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
