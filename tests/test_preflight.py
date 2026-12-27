import tempfile
import unittest
from pathlib import Path
from shutil import copytree,ignore_patterns
from simulation.preflight import ROOT,LOCK,check


class PackagingTests(unittest.TestCase):
    def test_clean_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'Data'
            copytree(ROOT,folder,ignore=ignore_patterns('Corner'))
            check(folder,LOCK,True)
            check(folder,LOCK,True)
            private = folder/'secret.txt'
            private.write_text('fixture')
            with self.assertRaises(ValueError):
                check(folder,LOCK)
            private.unlink()
            (folder/'Traffic/1.uxtraffic').write_text('bad')
            with self.assertRaises(ValueError):
                check(folder,LOCK,True)
