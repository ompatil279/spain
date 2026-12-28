from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from shapely import LineString
from traffic.calibrate import audit
from traffic.collect_states import capture
from traffic.segments import Section
from geospatial.integrity import digest


class ExportTests(TestCase):
    def test_capture_reject_html_and_deduplicate(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaises(ValueError):
                capture(folder,b'<html>403</html>')
            raw = b'8#20261228121051#2#4\n'
            self.assertEqual(capture(folder,raw),capture(folder,raw))
            self.assertEqual(len(list(folder.glob('*.dat'))),1)

    def test_review_to_holdout(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('TRANSIT_RELACIO_TRAMS.xls','TRANSIT_RELACIO_TRAM_PER_ITINERARI.xls',
                         'network.json','eix.net.xml'):
                (root/name).write_text('fixture')
            states = root/'test.dat'
            states.write_text('8#20260101121051#1#5\n8#20260102121051#5#5\n8#20260103121051#2#2\n')
            rows = root/'speeds.csv'
            network = digest(root/'eix.net.xml')
            rows.write_text('slot,network,edge,speed_mps,free_mps\n'+''.join(
                f'2026-01-0{i}T11:10:00Z,{network},x,{v},10\n' for i,v in enumerate([10,1,10],1)))
            args = SimpleNamespace(network=root,inventory=root,output=root/'a',states=[states],speeds=rows,
                                   vintage=date(2025,1,1),start=None,end=None,holdout=date(2026,1,3),review=None)
            section = Section('fixture',LineString([(0,0),(100,0)]),(1,))
            with patch('traffic.calibrate.definitions',return_value=({8:section},[])), \
                    patch('traffic.calibrate.network',return_value={'x':section.line}):
                _, result = audit(args)
                self.assertEqual(result['status'],'insufficient')
                args.review = root/'a/review.json'
                doc = json.loads(args.review.read_bytes())
                doc['decisions']['8'] = {'edges':['x'],'reason':'synthetic test'}
                args.review.write_text(json.dumps(doc))
                args.output = root/'b'
                counts, result = audit(args)
                self.assertEqual(counts['coverage']['paired'],3)
                self.assertEqual(result['model']['n'],1)
                self.assertEqual(result['model']['agreement'],0)
                self.assertEqual(len((args.output/'confusion.csv').read_text().splitlines()),11)
                features = json.loads((args.output/'errors.geojson').read_bytes())['features']
                self.assertEqual(features[0]['properties']['error_rate'],1)
                (root/'network.json').write_text('different')
                with self.assertRaisesRegex(ValueError,'stale review'):
                    audit(args)
