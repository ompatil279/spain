import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from infrastructure import check


class Discovery(unittest.TestCase):
    def test_missing_tool(self):
        with patch.dict(os.environ, PATH=""):
            p = subprocess.run([sys.executable, "infrastructure/check.py", "--json", "--require", "sumo"],
                               capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIsNone(json.loads(p.stdout)["sumo"])

    def test_broken_binary(self):
        self.assertIsNone(check.probe(sys.executable, "-c", "exit(1)"))

    def test_engine_version_fixture(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, UE_ROOT=tmp):
            root = Path(tmp) / "Engine"
            exe = root / "Binaries" / ("Win64/UnrealEditor.exe" if check.WIN else "Linux/UnrealEditor")
            exe.parent.mkdir(parents=True)
            exe.touch()
            (root / "Build").mkdir()
            (root / "Build/Build.version").write_text('{"MajorVersion":5,"MinorVersion":4,"PatchVersion":1}')
            self.assertEqual(check.engine(), "UE 5.4.1")
