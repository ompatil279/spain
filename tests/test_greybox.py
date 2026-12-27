import unittest
import shapely as s
from simulation.greybox import Mesh, surfaces, AREA


class GreyboxTests(unittest.TestCase):
    def test_half_open_courtyard_and_no_cut_wall(self):
        mesh = Mesh()
        shape = s.box(-6, -6, 6, 6).difference(s.box(-2, -2, 2, 2))
        mesh.shell(shape, s.box(0, -10, 10, 10), 12, lambda x, y: 0)
        vertices = list(mesh.ids)
        for key, indices in mesh.faces.items():
            triangles = [[vertices[i] for i in indices[j:j+3]] for j in range(0, len(indices), 3)]
            if key == 'roof':
                roof = s.union_all([s.Polygon(t) for t in triangles])
                self.assertAlmostEqual(roof.area, 64)
                self.assertFalse(roof.contains(s.Point(1, 1)))
            else:
                self.assertTrue(all(any(x != 0 for x, _, _ in t) for t in triangles))

    def test_priority_and_coverage(self):
        links = [(s.LineString([(-20, 0), (20, 0)]), {'highway': 'primary'}, {'source_id': 'a'}),
                 (s.LineString([(0, -20), (0, 20)]), {'highway': 'living_street'}, {'source_id': 'b'}),
                 (s.LineString([(12, -8), (12, 8)]), {'highway': 'footway', 'footway': 'crossing'}, {'source_id': 'c'})]
        masks, ledger = surfaces(links)
        self.assertTrue(masks['shared'].contains(s.Point(0, 0)))
        self.assertTrue(masks['crossing'].contains(s.Point(12, 0)))
        self.assertTrue(masks['ramp'].contains(s.Point(12, 10)))
        self.assertAlmostEqual(sum(m.area for m in masks.values()), AREA.area, places=3)
        self.assertTrue(all(x[-1] == 'inferred' for x in ledger))

    def test_published_tiles(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from simulation.walk import probe
        folder = Path('simulation/UrbanX/Content/UrbanXData/Grey')
        index = json.loads((folder/'index.json').read_bytes())
        self.assertEqual(len(index['tiles']), 36)
        self.assertFalse(index['approved'])
        with TemporaryDirectory() as tmp:
            probe(folder, Path(tmp))
            result = json.loads((Path(tmp)/'review.json').read_bytes())
            self.assertAlmostEqual(result['distance_m'], 300, delta=.2)
            self.assertGreaterEqual(len(result['changes_m']), 4)
            self.assertLess(result['max_delta_m'], .02)

    def test_grey_layout(self):
        from simulation.UrbanX.Tools.layout import grey_layout
        items = list(grey_layout())
        self.assertEqual(len(items), 122)
        self.assertEqual(sum(t.kind == "UrbanTraffic" for t in items), 1)
        for layer in ('Terrain', 'Roads', 'Buildings'):
            tiles = [t for t in items if t.kind == 'UrbanGreyTile' and t.layer == layer]
            self.assertEqual(len(tiles), 36)
            self.assertEqual(sum(not t.spatial for t in tiles), 4)
            self.assertEqual({t.xyz[2] for t in tiles}, {0})
        self.assertFalse(any(t.kind == 'Cube' and t.name.startswith('Floor') for t in items))

    def test_named_sidewalk_is_not_a_shared_street(self):
        masks, ledger = surfaces([(s.LineString([(0, 0), (20, 0)]),
                                   {'name': 'Carrer de Girona', 'highway':'footway','footway':'sidewalk'},
                                   {'source_id':'example'})])
        self.assertEqual(ledger[0][1:3], ['pavement',2.4])
        self.assertTrue(masks['shared'].is_empty)
