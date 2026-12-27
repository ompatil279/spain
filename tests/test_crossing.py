import unittest
from traffic.crossing import Authority, PATHS, length, point


class CrossingTests(unittest.TestCase):
    def test_phase_and_spacing(self):
        control = Authority()
        self.assertEqual(len(control.events),20)
        for tick in range(1,control.release):
            control.sample(tick,['rr','rr'],[],{})
        self.assertFalse(control.violations)
        for event in control.events:
            self.assertLess(event.end,control.release)
            path = PATHS[event.way]
            self.assertEqual(point(path,0),path[0])
            self.assertEqual(point(path,length(path)+1),path[-1])

    def test_negative_controls(self):
        control = Authority()
        first = control.events[0]
        x,y = PATHS[first.way][0]
        control.sample(first.start,['Gr','rr'],[['bus',x,y,90]],{'bus':12})
        self.assertIn([first.start,first.actor,'priority'],control.violations)
        self.assertIn([first.start,first.actor,'bus','clipping'],control.violations)
