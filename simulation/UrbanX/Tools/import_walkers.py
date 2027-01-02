"""One-shot Unreal Editor import of the original plaza walker pack."""
from pathlib import Path
import json

FINISH = json.loads((Path(__file__).resolve().parents[3] / 'art/walker_finish.json').read_text(encoding='utf8'))


def finish_materials(ue, mesh, destination):
    # FBX does not carry the Blender shader graph. Reapply roughness to
    # newly imported local materials only, never shared library assets.
    graph = ue.MaterialEditingLibrary
    targets = {}
    for slot in mesh.get_editor_property('materials'):
        material = slot.get_editor_property('material_interface')
        if not isinstance(material, ue.Material) or not material.get_path_name().startswith(destination+'/'):
            raise RuntimeError(f'Expected a local walker material in {destination}')
        label = material.get_name().split('_')[-1]
        if label not in FINISH or label in targets:
            raise RuntimeError(f'Unexpected walker material {label}')
        targets[label] = material
    if set(targets) != set(FINISH):
        raise RuntimeError('Incomplete walker material set')
    for label, material in targets.items():
        node = graph.create_material_expression(material, ue.MaterialExpressionConstant, -320, 320)
        node.set_editor_property('r', FINISH[label])
        if not graph.connect_material_property(node, '', ue.MaterialProperty.MP_ROUGHNESS):
            raise RuntimeError(f'Cannot connect {label} roughness')
        graph.recompile_material(material)
        if not ue.EditorAssetLibrary.save_loaded_asset(material, False):
            raise RuntimeError(f'Cannot save {label} material')



def install(ue, folder):
    assets = ue.EditorAssetLibrary
    jobs = []
    for variant in range(3):
        name = f'SK_Walker{variant}'
        target = f'/Game/UrbanX/Walkers/V{variant}'
        path = folder / (name+'.fbx')
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f'Missing walker source {path}')
        if assets.does_directory_exist(target):
            raise RuntimeError(f'Refusing to replace assets in {target}')
        options = ue.FbxImportUI()
        options.set_editor_property('automated_import_should_detect_type', False)
        options.set_editor_property('mesh_type_to_import', ue.FBXImportType.FBXIT_SKELETAL_MESH)
        for key, value in dict(import_mesh=True, import_as_skeletal=True,
                               import_animations=False, import_materials=True,
                               import_textures=False, create_physics_asset=False).items():
            options.set_editor_property(key, value)
        task = ue.AssetImportTask()
        for key, value in dict(automated=True, destination_path=target,
                               destination_name=name, filename=str(path),
                               factory=ue.FbxFactory(), options=options,
                               replace_existing=False, save=True).items():
            task.set_editor_property(key, value)
        jobs.append((task, target+'/'+name))
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task for task, _ in jobs])
    for _, path in jobs:
        mesh = assets.load_asset(path)
        if not isinstance(mesh, ue.SkeletalMesh) or not mesh.get_editor_property('skeleton'):
            raise RuntimeError(f'Skeletal import failed at {path}')
        if len(mesh.get_editor_property('materials')) != 7:
            raise RuntimeError(f'Expected seven clothing and body slots at {path}')
        finish_materials(ue, mesh, path.rsplit('/', 1)[0])
    (folder/'Walkers.ready').write_text('3', encoding='ascii')


if __name__ == '__main__':
    import unreal
    install(unreal, Path(unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()))/'WalkerSource')
