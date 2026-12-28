from unittest import TestCase
from shapely import LineString
from traffic.segments import Section, match


class SectionTests(TestCase):
    def setUp(self):
        self.inventory = {8: Section('test', LineString([(0,0),(100,0)]), (1,2))}
        self.edges = {'left':LineString([(0,1),(49,1)]),'right':LineString([(51,1),(99,1)])}

    def test_order_and_membership(self):
        row = match(self.inventory,dict(reversed(self.edges.items())))[8]
        self.assertEqual(row['edges'],['left','right'])
        self.assertEqual(row['itineraries'],(1,2))

    def test_reversed_direction(self):
        edges = {key:line.reverse() for key,line in self.edges.items()}
        self.assertEqual(match(self.inventory, edges)[8]['state'],'reverse')
        with self.assertRaises(ValueError):
            match(self.inventory, edges, {'8':dict(edges=['left'],reason='wrong direction')})

    def test_crossing_only(self):
        row = match(self.inventory, {'side':LineString([(50,-50),(50,50)])})[8]
        self.assertEqual(row['state'],'unmatched')
        self.assertFalse(row['edges'])

    def test_manual_review(self):
        self.edges['parallel'] = LineString([(0,3),(50,3)])
        row = match(self.inventory,self.edges)[8]
        self.assertEqual(row['state'],'ambiguous')
        self.assertFalse(row['edges'])
        review = {'8':dict(edges=['left','right'],reason='lane plans checked')}
        self.assertEqual(match(self.inventory,self.edges,review)[8]['state'],'reviewed')
        review['8']['edges'] = ['left','parallel']
        with self.assertRaises(ValueError):
            match(self.inventory,self.edges,review)
