import tempfile
import unittest
from pathlib import Path
import fiona
from contracts.offline import export, load, samples


class Offline(unittest.TestCase):
    def test_reload_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"bundle"
            data = samples()
            export(dest, data)
            self.assertEqual(load(dest), data)
            with fiona.open(dest/"survey.gpkg", layer="review_bounds") as layer:
                self.assertEqual(len(layer),10)
                self.assertEqual(layer.crs.to_epsg(),25831)
                self.assertTrue(all(f.properties["status"]=="review only" for f in layer))
            with self.assertRaises(FileExistsError):
                export(dest, data)
            (dest/"actor_sample.parquet").write_bytes(b"corrupted")
            with self.assertRaisesRegex(ValueError,"manifest"):
                load(dest)

    def test_bad_clock_is_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"bundle"
            data = samples()
            data["signal_sample"][0]["tick"] = 4
            with self.assertRaises(ValueError):
                export(dest,data)
            self.assertFalse(dest.exists())
