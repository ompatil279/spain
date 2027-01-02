"""Test the editor task contract without representing it as an Unreal import."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock

from simulation.UrbanX.Tools.import_walkers import install


class Asset:
    def __init__(self):
        self.skeleton = object()
        self.materials = list(range(7))

    def get_editor_property(self, name):
        return getattr(self, name)

    def set_editor_property(self, name, value):
        setattr(self, name, value)


class WalkerImport(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.ue = MagicMock()
        self.ue.AssetImportTask = self.ue.FbxImportUI = self.ue.SkeletalMesh = Asset
        self.assets = self.ue.EditorAssetLibrary
        self.assets.does_directory_exist.return_value = False
        self.assets.load_asset.return_value = Asset()
        self.submit = self.ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks
        for i in range(3):
            (self.folder/f'SK_Walker{i}.fbx').write_bytes(b'test fixture')
        self.receipt = self.folder/'Walkers.ready'

    def test_separate_skeletons(self):
        install(self.ue, self.folder)
        self.assertEqual(self.receipt.read_text(), '3')
        tasks, = self.submit.call_args.args
        self.assertEqual(len(tasks), 3)
        for i, task in enumerate(tasks):
            self.assertEqual(task.destination_path, f'/Game/UrbanX/Walkers/V{i}')
            self.assertEqual(task.destination_name, f'SK_Walker{i}')
            self.assertTrue(task.options.import_as_skeletal)
            self.assertFalse(task.replace_existing or task.options.import_animations)
            self.assertFalse(task.options.create_physics_asset)

    def test_existing_assets(self):
        self.assets.does_directory_exist.side_effect = [False, False, True]
        with self.assertRaisesRegex(RuntimeError, 'Refusing'):
            install(self.ue, self.folder)
        self.submit.assert_not_called()

    def test_missing_input(self):
        (self.folder/'SK_Walker2.fbx').unlink()
        with self.assertRaisesRegex(RuntimeError, 'Missing'):
            install(self.ue, self.folder)
        self.submit.assert_not_called()

    def test_receipt_requires_all_meshes(self):
        for field, value in [('skeleton', None), ('materials', [])]:
            with self.subTest(field=field):
                broken = Asset()
                setattr(broken, field, value)
                self.assets.load_asset.side_effect = [Asset(), Asset(), broken]
                with self.assertRaises(RuntimeError):
                    install(self.ue, self.folder)
                self.assertFalse(self.receipt.exists())
