"""Check continuous sweeps of the runtime routes against the shop kit."""
import csv
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from collections import defaultdict
from shapely.geometry import box, LineString
from art.kit import config, generate


@unittest.skipUnless(shutil.which('g++'), 'requires C++17')
class VisitClearance(unittest.TestCase):
    def test_customer_sweeps(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'queue.exe'
            subprocess.run(['g++','-std=c++17',str(root/'art/queue_probe.cpp'),
                            '-o',str(exe)],check=True)
            data = subprocess.check_output([str(exe)],text=True)
        kit = generate(config())
        paths = defaultdict(list)
        for label,tick,i,x,y,_ in csv.reader(io.StringIO(data)):
            if int(tick)<800 or label=='books':
                paths[label,i].append((int(tick),float(x),float(y)))
        self.assertEqual(len(paths),4)
        for (label,i),points in paths.items():
            counter, = [p for p in kit if p.group==label]
            cx,cy,cz = counter.center
            floor = cz-counter.size[2]/2
            self.assertEqual(points[-1][0]-points[0][0]+1,len(points))
            sweep = LineString([(cx+x/100,cy-y/100) for _,x,y in points]).buffer(.30)
            for p in kit:
                x,y,z=p.center
                a,b,h=(v/2 for v in p.size)
                if p.solid and z+h>floor+.01 and z-h<floor+1.76:
                    self.assertFalse(sweep.intersects(box(x-a,y-b,x+a,y+b)),(label,i,p))
