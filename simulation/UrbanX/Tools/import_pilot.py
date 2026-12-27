"""Run only from an isolated Unreal Editor process using Build.ps1."""
from pathlib import Path
import sys
import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import LAYERS, MAP, layout, grey_layout
import os

ROOT = "/Game/UrbanX/Layers"
assets = ue.EditorAssetLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
layers = ue.get_editor_subsystem(ue.DataLayerEditorSubsystem)


def require(value, message):
    if not value:
        raise RuntimeError(message)
    return value


def make_layer(name):
    factory = ue.DataAssetFactory()
    factory.set_editor_property("data_asset_class", ue.DataLayerAsset)
    asset = require(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "DL_" + name, ROOT, ue.DataLayerAsset, factory), name)
    asset.set_editor_property("data_layer_type", ue.DataLayerType.RUNTIME)
    require(assets.save_loaded_asset(asset, False), "save " + name)
    instance = require(layers.create_data_layer_instance(
        ue.DataLayerCreationParameters(data_layer_asset=asset)), "instance " + name)
    layers.set_data_layer_initial_runtime_state(instance, ue.DataLayerRuntimeState.ACTIVATED)
    return instance


def build():
    for path in [MAP] + [ROOT + "/DL_" + name for name in LAYERS]:
        if assets.does_asset_exist(path):
            raise RuntimeError("Refusing to replace " + path + ". Use a fresh checkout.")
    cube = require(assets.load_asset("/Engine/BasicShapes/Cube.Cube"), "engine cube")
    require(levels.new_level(MAP, is_partitioned_world=True), "new partitioned level")
    require(ue.UrbanImportLibrary.enable_streaming(), "enable world streaming")
    groups = {name: make_layer(name) for name in LAYERS}
    items = list(grey_layout() if os.environ.get("URBANX_GREY") == "1" else layout())
    for item in items:
        cls = ue.StaticMeshActor if item.kind == "Cube" else getattr(ue, item.kind)
        rotation = ue.Rotator(pitch=-42 if item.kind == "DirectionalLight" else 0, yaw=item.yaw)
        actor = require(actors.spawn_actor_from_class(cls, ue.Vector(*item.xyz), rotation), item.name)
        actor.set_actor_label(item.name)
        actor.set_editor_property("is_spatially_loaded", item.spatial)
        if item.kind == "Cube":
            component = actor.get_editor_property("static_mesh_component")
            require(component.set_static_mesh(cube), item.name)
            actor.set_actor_scale3d(ue.Vector(*item.scale))
            if item.layer == "Debug" and item.name != "Scale_1m":
                actor.set_actor_enable_collision(False)
        elif item.kind == "UrbanGreyTile":
            actor.set_editor_property("shells", item.layer == "Buildings")
            actor.set_editor_property("roads", item.layer == "Roads")
        elif item.kind == "UrbanCell":
            actor.set_editor_property("building_overlay", item.layer == "Buildings")
        elif item.kind in ("DirectionalLight", "SkyLight"):
            actor.get_component_by_class(ue.LightComponentBase).set_mobility(ue.ComponentMobility.MOVABLE)
        if item.layer:
            require(layers.add_actor_to_data_layer(actor, groups[item.layer]), "layer " + item.name)
        actual = actor.get_actor_location()
        if any(abs(a-b) > .1 for a, b in zip((actual.x, actual.y, actual.z), item.xyz)):
            raise RuntimeError("Spawn displaced " + item.name)
    require(levels.save_current_level(), "save map")
    require(ue.EditorLoadingAndSavingUtils.save_dirty_packages(True, True), "external actors")
    marker = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Pilot.ready"
    marker.write_text(f"{MAP} {len(items)}", encoding="ascii")
    ue.log("URBANX saved " + marker.read_text(encoding="ascii"))


build()
