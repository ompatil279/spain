import tempfile
import unittest
from pathlib import Path
from shapely.geometry import box
from geospatial.osm import assemble, clip, read


class Import(unittest.TestCase):
    def test_courtyard_tiles(self):
        outer = [[(0,0),(10,0),(10,10)],[(0,0),(0,10),(10,10)]]
        poly = assemble(outer,[list(box(3,3,7,7).exterior.coords)])
        self.assertEqual(poly.area,84)
        left,right = [clip(poly,b) for b in (box(0,0,5,10),box(5,0,10,10))]
        self.assertEqual(left.intersection(right).area,0)
        self.assertTrue(left.union(right).equals(poly))
        with self.assertRaises(ValueError):
            assemble(outer,[list(box(13,3,17,7).exterior.coords)])

    def test_topology_and_missing_lane(self):
        xml = """<osm version="0.6">
        <node id="1" lon="2.171" lat="41.395"/><node id="2" lon="2.172" lat="41.395"/>
        <way id="3"><nd ref="1"/><nd ref="2"/><tag k="highway" v="cycleway"/>
        <tag k="oneway" v="-1"/><tag k="sidewalk" v="left"/><tag k="access" v="private"/></way>
        <relation id="4"><member type="way" ref="3" role="from"/>
        <member type="way" ref="99" role="to"/><tag k="type" v="restriction"/></relation>
        <way id="5"><nd ref="1"/><nd ref="2"/><tag k="building" v="yes"/></way></osm>"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"test.osm"
            p.write_text(xml)
            raw,f,bad = read(p,box(430000,4582000,431000,4584000))
        link = f["osm:way:3"]
        self.assertIsNone(link["lane_count"])
        self.assertEqual(link["tags"]["oneway"],"-1")
        self.assertEqual(link["tags"]["access"],"private")
        self.assertEqual(raw["osm:relation:4"]["members"][0],("osm:way:3","from"))
        self.assertEqual(len(bad),2)
