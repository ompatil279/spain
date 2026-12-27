"""Blender background review. World space uses east, north, up in metres."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TILES = ROOT/'simulation/UrbanX/Content/UrbanXData/Grey'
COLORS = dict(road=(.095,.10,.11), ground=(.32,.31,.28), crossing=(.8,.78,.73),
              cycle=(.15,.35,.25), shared=(.52,.44,.34), pavement=(.55,.53,.49),
              curb=(.66,.63,.58), ramp=(.57,.55,.50), roof=(.37,.21,.15), wall=(.68,.56,.42))


def material(key, color):
    mat = bpy.data.materials.new(key)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = .75
    return mat


def geometry(name, vertices, faces, mat, collection):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    mesh.materials.append(mat)
    return obj


def city(scene, omit=None):
    mats = {key: material(key, rgb) for key, rgb in COLORS.items()}
    for file in sorted(TILES.glob('E*.json')):
        tile = json.loads(file.read_bytes())
        for key, ids in tile['faces'].items():
            vertices = tile['vertices']
            faces = [ids[i:i+3] for i in range(0, len(ids), 3)]
            if omit and key == 'wall':
                faces = [f for f in faces if not omit([vertices[i] for i in f])]
            geometry(file.stem+'_'+key, vertices, faces, mats[key], scene.collection)


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 960
    scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new('Calibration daylight')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.53, .73, 1, 1)
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 60))
    sun = bpy.context.object
    sun.data.energy = 4
    sun.data.angle = .04
    sun.data.color = (1,.84,.65)
    sun.rotation_euler = Vector((-.95,.5,-1.25)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    return scene


def render(scene, path, pos, target, lens):
    camera = scene.camera
    camera.location = pos
    camera.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    camera.data.lens = lens
    camera.data.clip_end = 600
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    out.mkdir(exist_ok=True)
    scene = setup()
    city(scene)
    render(scene, out/'eye.png', (-2.5,-3.5,1.60105), (-25,10,10), 17)
