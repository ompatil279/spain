"""Cross-check portable C++ props against the actual authored counter kit."""
import csv
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from art.kit import config, generate


@unittest.skipUnless(shutil.which('g++'), 'requires a C++17 compiler')
class PickupFit(unittest.TestCase):
    def test_counter_support_and_equipment_clearance(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp)/'pickup.exe'
            subprocess.run(['g++','-std=c++17',str(root/'art/pickup_probe.cpp'),
                            '-o',str(binary)],check=True)
            lines = subprocess.check_output([str(binary)],text=True)
        kit = generate(config())
        seen = {'books':0, 'cafe':0}
        supported = set()
        for label,_,*values in csv.reader(io.StringIO(lines)):
            seen[label] += 1
            dx,dy,dz,w,d,h,*_ = map(float,values)
            counter, = [p for p in kit if p.group==label]
            x,y,z = counter.center
            center = (x+dx/100,y-dy/100,z+counter.size[2]/2+dz/100)
            size = (w/100,d/100,h/100)
            for part in kit:
                reach = [(a+b)/2-abs(u-v) for a,b,u,v in
                         zip(size,part.size,center,part.center)]
                self.assertLessEqual(min(reach),1e-6,(label,part))
                if abs(center[2]-size[2]/2-part.center[2]-part.size[2]/2)<1e-6:
                    if all(abs(center[k]-part.center[k])+size[k]/2 <= part.size[k]/2+1e-6
                           for k in (0,1)):
                        supported.add(label)
        self.assertEqual(seen,{'books':6,'cafe':6})
        self.assertEqual(supported,set(seen))
