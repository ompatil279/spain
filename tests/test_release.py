from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from release.audit import check_name, checksum, inventory, scan


class Release(unittest.TestCase):
    def test_paths_and_markers(self):
        for name in ("a/../b", "a\\..\\b", "D:/raw", "data.LAZ", "x/.env.local",
                     "private/info", "file.key ", "x:ads", "/outside"):
            self.assertRaises(ValueError, check_name, name)
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"log"
            p.write_bytes(b"x"*(1024**2-8)+b"-----BEGIN "+b"PRIVATE KEY-----")
            self.assertRaises(ValueError, scan, p)

    def test_package_inventory(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"Offline"
            root.mkdir()
            revision = "c"*40
            (root/"SOURCE_REVISION.txt").write_text(revision)
            (root/"NOTICE.txt").write_text("OpenStreetMap ODbL ICGC CC BY 4.0")
            (root/"UrbanX.exe").write_text("inert inventory test")
            listing = Path(tmp)/"inventory.csv"
            rows = [f"{p.name},{checksum(p)}" for p in root.iterdir()]
            listing.write_text("File,SHA256\n"+"\n".join(rows)+"\n", encoding="utf-8-sig")
            self.assertEqual(inventory(root, listing, revision)["distribution"], "HOLD")
            self.assertRaises(ValueError, inventory, root, listing, "a"*40)
            extra = root/"Extra.txt"
            extra.write_text("unexpected")
            self.assertRaises(ValueError, inventory, root, listing, revision)
            extra.unlink()
            (root/"NOTICE.txt").write_text("changed")
            self.assertRaises(ValueError, inventory, root, listing, revision)
            with listing.open("a") as f:
                f.write(rows[0].upper()+"\n")
            self.assertRaisesRegex(ValueError, "ambiguous", inventory, root, listing, revision)
