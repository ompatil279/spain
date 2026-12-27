from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from benchmarks.review import compare,read


class BenchmarkTests(unittest.TestCase):
    def test_synthetic_negative_controls(self):
        with TemporaryDirectory() as tmp:
            files=[]
            for i in range(3):
                p=Path(tmp)/str(i)
                with p.open('w') as f:
                    f.write('elapsed_s,frame_ms,tick,e_m,n_m,eye_z_m,yaw,pitch,fov,ram_bytes,width,height,rate,frozen,view,weather,seed\n')
                    for j in range(1,4501):
                        f.write(f'{j/50},20,{j*2//5},{j/50},0,1.60,90,0,90,{300+i},1920,1080,1,0,0,0,279\n')
                files.append(p)
            self.assertTrue(compare(files)['frame_target_met'])
            with self.assertRaises(ValueError):
                compare([p]*3)
            txt=p.read_text()
            p.write_text(txt.replace('1920','1280'))
            with self.assertRaises(ValueError):
                read(p,90)
            p.write_text(txt.replace('1,0,0,0,279','1,1,0,0,279'))
            with self.assertRaises(ValueError):
                read(p,90)

    def test_rehearsal(self):
        from benchmarks.guide import review,route
        report=review()
        self.assertEqual(report['conflicts'],[])
        self.assertEqual(len(route()),301)
        self.assertLess(report['distance_m'],90)
