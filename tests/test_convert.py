import unittest
import zlib
from shapely.geometry import LineString
from simulation.convert import OUTPUT, FRAME, PIN, segments


class Review(unittest.TestCase):
    def test_integrity(self):
        head, body = OUTPUT.read_bytes().split(b"\n",1)
        self.assertEqual(head.decode().split(), ["UX05","REVIEW",PIN,"11142084213","6400","50000",
                                                 str(len(body.splitlines())), str(zlib.crc32(body))])

    def test_split(self):
        e,n = FRAME["origin_en_m"]
        line = LineString([(e-1,n+1),(e+1,n+1)])
        self.assertEqual(list(segments(line,-1,0)),[(-100,100,0,100)])
        self.assertEqual(list(segments(line,0,0)),[(0,100,100,100)])
