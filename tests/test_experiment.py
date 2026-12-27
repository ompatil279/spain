import json
import unittest
from pathlib import Path
from traffic.experiment import delta,metrics,SEEDS


class Pairs(unittest.TestCase):
    def test_survivor_bias(self):
        wanted={'slow','fast','medium'}
        a=metrics(wanted,wanted,{'slow':100,'fast':1,'medium':40},set(),set(),[2,4],10,0)
        b=metrics(wanted,{'fast'},{'fast':1},{'medium'},set(),[2,4],3,0)
        self.assertEqual(b['completion'],1/3)
        self.assertEqual((b['uninserted'],b['rejected']),(1,1))
        for v in (a,b):
            v.update(seed=279,input='same')
        self.assertTrue(delta(a,b)['survivor_bias'])
        b['input']='different'
        with self.assertRaises(ValueError):
            delta(a,b)

    def test_published_pairs(self):
        report=json.loads(Path('docs/evidence/16-pairs.json').read_bytes())
        self.assertTrue(report['no_change_matched'])
        self.assertEqual([r['baseline']['seed'] for r in report['pairs']],SEEDS)
        for row in report['pairs']:
            self.assertEqual(delta(row['baseline'],row['closure']),row['delta'])
            for side in ('baseline','closure'):
                m=row[side]
                self.assertEqual(m['samples'],60)
                self.assertEqual(m['requested'],m['inserted']+m['uninserted']+m['rejected'])
                self.assertEqual(m['inserted'],m['completed']+m['unfinished'])
                self.assertEqual(m['teleported'],0)
