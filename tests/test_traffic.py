import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from traffic.network import ROUTES, CLASSES, allowed
from traffic.run import ledger, routes, SEED, WINDOWS


class TrafficTests(unittest.TestCase):
    def test_deterministic_demand(self):
        kinds = set()
        for hour, count in WINDOWS.items():
            plan = ledger(hour,SEED)
            self.assertEqual(plan,ledger(hour,SEED))
            self.assertNotEqual(plan['trips'],ledger(hour,SEED+1)['trips'])
            self.assertEqual(len(plan['trips']),count)
            self.assertTrue(plan['synthetic'])
            self.assertIn(f'T{hour-1:02d}:00:00',plan['start_utc'])
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp)/'routes.xml'
                routes(plan,output)
                vehicles = ET.parse(output).findall('vehicle')
                self.assertEqual(len(vehicles),count)
                times = [float(t.get('depart')) for t in vehicles]
                self.assertEqual(times, sorted(set(times)))
                self.assertLess(max(times),60)
                for item in vehicles:
                    kinds.add(item.get('type'))
                    self.assertIn(item.get('route'),allowed(item.get('type')))
        self.assertEqual(kinds,set(CLASSES))

    def test_protected_footways(self):
        self.assertEqual(allowed('bike'),('cycle',))
        self.assertEqual(allowed('truck'),('arago',))
        for edges in ROUTES.values():
            self.assertFalse({'1201763787','1201763788'} & {e.split('#')[0] for e in edges})
