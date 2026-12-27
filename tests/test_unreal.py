import json
import unittest
from pathlib import Path

PROJECT = Path("simulation/UrbanX")


class ProjectTests(unittest.TestCase):
    def test_editor_isolation(self):
        spec = json.loads((PROJECT / "UrbanX.uproject").read_text())
        self.assertEqual({m["Name"]: m["Type"] for m in spec["Modules"]},
                         {"UrbanX": "Runtime", "UrbanXEditor": "Editor"})
        for p in spec["Plugins"]:
            if p["Name"] not in ("EnhancedInput", "ProceduralMeshComponent", "Niagara", "Metasound"):
                self.assertEqual(p["TargetAllowList"], ["Editor"])
        for path in (PROJECT / "Source/UrbanX").glob("*"):
            self.assertNotIn("UnrealEd", path.read_text())
        self.assertNotIn("UrbanXEditor", (PROJECT / "Source/UrbanX.Target.cs").read_text())

    def test_offline_staging(self):
        config = (PROJECT / "Config/DefaultGame.ini").read_text()
        self.assertIn('DirectoriesToAlwaysStageAsUFS=(Path="UrbanXData")', config)
        self.assertTrue((PROJECT / "Content/UrbanXData/Eixample.uxcity").is_file())
        self.assertIn("/Game/UrbanX/Maps/Pilot", config)
        self.assertIn("/Script/UrbanX.UrbanGameMode", (PROJECT / "Config/DefaultEngine.ini").read_text())


class PilotTests(unittest.TestCase):
    def setUp(self):
        from simulation.UrbanX.Tools.layout import layout
        self.scene = list(layout())
        self.assertEqual(self.scene, list(layout()))
        self.assertEqual(len({x.name for x in self.scene}), len(self.scene))

    def test_coverage(self):
        from simulation.UrbanX.Tools.layout import CELL
        centres = {((n+.5)*CELL, (e+.5)*CELL) for n in range(-3, 3) for e in range(-3, 3)}
        for layer in ("Terrain", "Roads", "Buildings"):
            tiles = [x for x in self.scene if x.layer == layer and not x.name.startswith("Edge")]
            self.assertEqual(len(tiles), 36)
            self.assertEqual({x.xyz[:2] for x in tiles}, centres)
            if layer != "Terrain":
                self.assertTrue(all(x.spatial for x in tiles))
            else:
                self.assertEqual(sum(not x.spatial for x in tiles), 4)
                for tile in tiles:
                    self.assertEqual(tile.scale[:2], (CELL/100, CELL/100))
                    self.assertEqual(tile.xyz[2] + tile.scale[2]*50, 0)

    def test_spawn_and_reference(self):
        start, = (x for x in self.scene if x.kind == "PlayerStart")
        self.assertGreater(start.xyz[2], 96)
        self.assertFalse(start.spatial)
        items = {x.name: x for x in self.scene}
        self.assertEqual(items["OSM_11142084213"].xyz[:2], (0, 0))
        self.assertEqual(items["Scale_1m"].scale, (1, 1, 1))
        self.assertGreater(items["North"].xyz[0], 0)
        floors = []
        for x in self.scene:
            if x.kind != "Cube":
                continue
            delta = [abs(start.xyz[i]-x.xyz[i])-50*x.scale[i] for i in (0, 1)]
            if max(delta) < 34:
                self.assertLess(max(delta), -34)
                floors.append(x)
        self.assertEqual([x.name for x in floors], ["Floor_E-1_N-1"])
        self.assertFalse(floors[0].spatial)
