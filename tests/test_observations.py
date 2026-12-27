from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from simulation.observations import observe,select,timestamp,read


class Observations(TestCase):
    time = timestamp('2026-06-21T07:00:00+02:00')
    row = dict(idema='TEST',lon=2.1709,lat=41.395,ta=19,fint='2026-06-21T04:50:00',vv=3,prec=.4)

    def test_observation_time_and_range(self):
        r=select([self.row,dict(self.row,lon=0),dict(self.row,fint='2026-06-22T00:00:00')],'TEST',self.time)
        self.assertEqual(r['age_s'],600)
        self.assertLess(r['distance_km'],.01)
        self.assertFalse(select([dict(self.row,ta=float('nan'))],'TEST',self.time))

    @patch.dict('os.environ',{'AEMET_API_KEY':'private-fixture'})
    def test_cache_and_failover(self):
        with TemporaryDirectory() as folder:
            base=Path(folder)
            self.assertEqual(observe('TEST',self.time,base)['mode'],'manual')
            with patch('simulation.observations.read',side_effect=[
                    {'estado':200,'datos':'https://opendata.aemet.es/data/test'},[self.row]]):
                self.assertEqual(observe('TEST',self.time,base,True)['mode'],'observed')
            self.assertNotIn('private-fixture',(base/'TEST.json').read_text())
            with patch('simulation.observations.read',side_effect=OSError()):
                self.assertEqual(observe('TEST',self.time,base,True)['mode'],'observed')
            self.assertEqual(observe('TEST',self.time+timedelta(hours=2),base)['mode'],'manual')
            with self.assertRaises(ValueError):
                observe('../bad',self.time,base)
            with self.assertRaises(ValueError):
                read('https://example.org/',{})
