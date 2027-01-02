"""Exercise the exact rig tables consumed by Blender and the Windows pilot."""
import csv
import math
from pathlib import Path
from shutil import which
from subprocess import check_output
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "art/rig_poses.csv"


class WalkerPoses(TestCase):
    def test_face_controls(self):
        with TABLE.open(encoding="ascii", newline="") as source:
            groups = {}
            for row in csv.DictReader(source):
                key = int(row["variant"]), int(row["pose"])
                bones = groups.setdefault(key, {})
                self.assertNotIn(row["bone"], bones)
                self.assertLess(int(row["parent"]), len(bones))
                self.assertTrue(all(math.isfinite(float(row[c])) for c in "xyzuvw"))
                bones[row["bone"]] = row
        self.assertEqual(set(groups), {(i, p) for i in range(3) for p in range(5)})
        for (variant, pose), bones in groups.items():
            self.assertEqual(len(bones), 25)
            self.assertEqual(list(bones)[4], "head")
            self.assertEqual(list(bones), list(groups[variant, 0]))
            for side in ("l", "r"):
                for name in ("lid_upper", "lid_lower", "brow", "lip"):
                    self.assertEqual(bones[f"{name}_{side}"]["parent"], "4")
                def point(name):
                    return tuple(float(bones[f"{name}_{side}"][c]) for c in "xyz")
                aperture = math.dist(point("lid_upper"), point("lid_lower"))
                scale = float(bones["head"]["scale"])
                self.assertAlmostEqual(aperture / scale, .06 if pose == 4 else 1.5, places=6)

    @skipUnless(which("g++"), "Regenerate with the portable C++ compiler on Linux")
    def test_probe_matches_export_and_replays(self):
        with TemporaryDirectory() as tmp:
            probe = Path(tmp) / "rig_probe.exe"
            check_output(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                          str(ROOT / "art/rig_probe.cpp"), "-o", str(probe)])
            # Allow newline and last-place libm rounding differences across platforms.
            compiled = list(csv.reader(check_output([probe], text=True).splitlines()))
            with TABLE.open(encoding="ascii", newline="") as source:
                expected = list(csv.reader(source))
            self.assertEqual(len(expected), len(compiled))
            self.assertEqual(expected[0], compiled[0])
            for actual, saved in zip(compiled[1:], expected[1:]):
                self.assertEqual(actual[:6], saved[:6])
                for a, b in zip(actual[6:], saved[6:]):
                    self.assertAlmostEqual(float(a), float(b), places=6)
            def preview(mode):
                raw = check_output([probe, mode], text=True)
                self.assertEqual(raw, check_output([probe, mode], text=True))
                rows = list(csv.DictReader(raw.splitlines()))
                self.assertEqual(len(rows), 120 * 3 * 25)
                return {(int(r["variant"]), int(r["pose"])): float(r["yaw"])
                        for r in rows if r["bone"] == "head"}
            idle, reacting = preview("--idle"), preview("--reaction")
            for variant in range(3):
                for tick in (0, 9, 119):
                    self.assertEqual(idle[variant, tick], reacting[variant, tick])
                self.assertLess(reacting[variant, 28], 0)
                self.assertGreater(reacting[variant, 81], 0)
