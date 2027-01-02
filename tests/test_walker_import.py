"""Test the editor task contract without representing it as an Unreal import."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock

from simulation.UrbanX.Tools.import_walkers import FINISH, finish_materials, install


class Asset:
    def __init__(self):
        self.skeleton = object()
        self.materials = list(range(7))

    def get_editor_property(self, name):
        return getattr(self, name)

    def set_editor_property(self, name, value):
        setattr(self, name, value)


def walker(variant):
    mesh = Asset()
    mesh.materials = []
    for name in FINISH:
        slot = Asset()
        material = Asset()
        material.get_name = lambda n=name: f'UX{variant}_{n}'
        material.get_path_name = lambda n=name: f'/Game/UrbanX/Walkers/V{variant}/UX{variant}_{n}'
        slot.material_interface = material
        mesh.materials.append(slot)
    return mesh


class WalkerImport(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.ue = MagicMock()
        self.ue.AssetImportTask = self.ue.FbxImportUI = self.ue.SkeletalMesh = Asset
        self.assets = self.ue.EditorAssetLibrary
        self.assets.does_directory_exist.return_value = False
        self.ue.Material = Asset
        self.assets.load_asset.side_effect = [walker(i) for i in range(3)]
        self.submit = self.ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks
        for i in range(3):
            (self.folder/f'SK_Walker{i}.fbx').write_bytes(b'test fixture')
        self.receipt = self.folder/'Walkers.ready'

    def test_separate_skeletons(self):
        install(self.ue, self.folder)
        self.assertEqual(self.receipt.read_text(), '3')
        graph = self.ue.MaterialEditingLibrary
        self.assertEqual(graph.connect_material_property.call_count, 21)
        self.assertEqual(self.assets.save_loaded_asset.call_count, 21)
        tasks, = self.submit.call_args.args
        self.assertEqual(len(tasks), 3)
        for i, task in enumerate(tasks):
            self.assertEqual(task.destination_path, f'/Game/UrbanX/Walkers/V{i}')
            self.assertEqual(task.destination_name, f'SK_Walker{i}')
            self.assertTrue(task.options.import_as_skeletal)
            self.assertFalse(task.replace_existing or task.options.import_animations)
            self.assertFalse(task.options.create_physics_asset)

    def test_shared_materials_untouched(self):
        with self.assertRaisesRegex(RuntimeError, 'local walker'):
            finish_materials(self.ue, walker(0), '/Game/UrbanX/Walkers/V1')
        self.ue.MaterialEditingLibrary.create_material_expression.assert_not_called()

    def test_finish_link_failure(self):
        self.ue.MaterialEditingLibrary.connect_material_property.return_value = False
        with self.assertRaisesRegex(RuntimeError, 'Cannot connect'):
            install(self.ue, self.folder)
        self.assertFalse(self.receipt.exists())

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
                self.assets.load_asset.side_effect = [walker(0), walker(1), broken]
                with self.assertRaises(RuntimeError):
                    install(self.ue, self.folder)
                self.assertFalse(self.receipt.exists())
