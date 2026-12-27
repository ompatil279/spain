import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from geospatial.integrity import ROOT, verify


class Integrity(unittest.TestCase):
    def test_register(self):
        verify()
        rows = json.loads((ROOT / "inputs/sources.json").read_text(encoding="utf8"))
        self.assertEqual(len({r["workbook"]["url"] for r in rows}), 14)
        self.assertTrue(all(r["terms"] and r["access"] and r["coverage"] for r in rows))

    def test_tamper_missing_extra(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            shutil.copytree(ROOT / "inputs", base / "inputs")
            shutil.copy(ROOT / "manifest.json", base)
            verify(base)
            source = base / "inputs/sources.json"
            for change in (lambda: (base / "inputs/extra").touch(),
                           lambda: source.write_bytes(b"modified"), source.unlink):
                change()
                with self.assertRaises(ValueError):
                    verify(base)
                (base / "inputs/extra").unlink(missing_ok=True)
