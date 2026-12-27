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
            if p["Name"] != "EnhancedInput":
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
