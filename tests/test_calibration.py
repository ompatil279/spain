from datetime import date, datetime, timedelta, timezone
import tempfile
from pathlib import Path
from unittest import TestCase
from traffic.calibration import STEP, align, evaluate, observations, speeds


class Calibration(TestCase):
    def test_missing_and_forecast(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/'states.dat'
            src.write_text('8#20261228121051#2#5\n8#20261228122002#0#3\n8#20261228122500#6#2\n')
            obs = observations([src,src])
            start = datetime(2026,12,28,11,10,tzinfo=timezone.utc)
            self.assertEqual(obs[start,8],2)
            mapping = {8:dict(edges=['a','b'],state='reviewed',candidates=[
                dict(edge='a',length_m=3),dict(edge='b',length_m=1)])}
            sim = {(start,'a'):.8}
            rows,counts,gaps = align(mapping,obs,sim,start,start+4*STEP)
            self.assertFalse(rows)
            self.assertEqual(counts,dict(expected=4,missing_speed=1,missing=1,no_data=1,closure=1))
            self.assertEqual(len(gaps),4)
            sim[start,'b']=0
            self.assertEqual(align(mapping,obs,sim,start,start+STEP)[0][0][2:],(40,2))
            mapping[8]['state']='candidate'
            self.assertFalse(align(mapping,obs,sim,start,start+STEP)[0])

    def test_conflicting_and_ambiguous(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'x'
            for text in ('8#20261228121051#2#5\n8#20261228121051#4#5','8#20261025023000#2#2'):
                path.write_text(text)
                with self.assertRaises(ValueError):
                    observations([path])

    def test_speed_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'x'
            path.write_text('slot,network,edge,speed_mps,free_mps\n2026-12-28T12:10:00+01:00,n,e,5,10\n')
            self.assertEqual(list(speeds(path,'n').values()),[.5])
            with self.assertRaises(ValueError):
                speeds(path,'other')

    def test_chronological_holdout(self):
        origin = datetime(2026,1,1,8)
        rows = [(origin+timedelta(days=i),8,loss,cat) for i,(loss,cat) in
                enumerate([(5,1),(90,5),(5,1),(90,4)])]
        split = date(2026,1,3)
        a = evaluate(rows,split)
        b = evaluate(rows[:2]+[(t,k,x,3) for t,k,x,y in rows[2:]],split)
        self.assertEqual(a['loss_to_class'],b['loss_to_class'])
        self.assertEqual(a['hour_to_class'],b['hour_to_class'])
        self.assertEqual(a['model']['n'],a['baseline']['n'])
        self.assertEqual(a['model']['agreement'],.5)
        self.assertEqual(a['model']['recall'],[1,None,None,0,None])
        self.assertEqual(a['model']['confusion'][3][4],1)
        self.assertEqual(a['errors'][8]['model_errors'],1)
        self.assertEqual(evaluate(rows[:2],split)['status'],'insufficient')

    def test_sumo_interval_contract(self):
        from traffic.edge_speeds import convert
        from geospatial.integrity import digest
        with tempfile.TemporaryDirectory() as folder:
            network, data, out = [Path(folder)/x for x in ('network','data','out')]
            network.write_text('<net><edge id="a"><lane speed="10"/></edge>'
                               '<edge id="b"><lane speed="15"/></edge></net>')
            data.write_text('<meandata><interval begin="0" end="300">'
                            '<edge id="a" speed="4" sampledSeconds="20"/>'
                            '<edge id="b" speed="15" sampledSeconds="0"/></interval></meandata>')
            epoch = datetime(2026,1,1,tzinfo=timezone.utc)
            self.assertEqual(convert(network,data,epoch,out),1)
            self.assertEqual(speeds(out,digest(network)),{(epoch,'a'):.4})
            data.write_text('<meandata><interval begin="0" end="240"/></meandata>')
            with self.assertRaises(ValueError):
                convert(network,data,epoch,Path(folder)/'short')
