"""One-shot Unreal Editor import of the original plaza walker pack."""
from pathlib import Path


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
    (folder/'Walkers.ready').write_text('3', encoding='ascii')


if __name__ == '__main__':
    import unreal
    install(unreal, Path(unreal.Paths.convert_relative_path_to_full(
        unreal.Paths.project_saved_dir()))/'WalkerSource')
