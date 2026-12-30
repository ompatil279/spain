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

    def test_upgrade_only_the_exact_previous_pair(self):
        from unittest.mock import patch
        from simulation.preflight import manifest
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'Data'
            copytree(ROOT,folder,ignore=ignore_patterns('Corner'))
            check(folder,LOCK,True)
            for tile in (folder/'Corner').glob('*.json'):
                tile.write_text('prior')
            prior = {k:v for k,v in manifest(folder).items() if k.startswith('Corner/')}
            with patch('simulation.preflight.PRIOR',prior):
                check(folder,LOCK,True)
                tile.write_text('local edit')
                with self.assertRaises(ValueError):
                    check(folder,LOCK,True)
                self.assertEqual(tile.read_text(),'local edit')
