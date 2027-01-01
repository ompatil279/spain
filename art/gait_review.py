"""Blender staging of the three controlled C++ contact samples, in cm."""
import csv
import math
import sys

import bpy
from mathutils import Vector

source, output = sys.argv[sys.argv.index('--')+1:]
with open(source, newline='') as stream:
    rows = [tuple(map(float, r)) for r in list(csv.reader(stream))[1:]]
if len(rows) != 3:
    raise ValueError('Expected three contact poses')

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 64
scene.cycles.use_denoising = False
scene.render.resolution_x = 1240
scene.render.resolution_y = 540
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 94
scene.world = bpy.data.worlds.new('Soft studio')
scene.world.color = (.6, .69, .8)


def material(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    return m


coat = material('Teal coat', (.015, .30, .29))
pants = material('Slate trousers', (.055, .09, .15))
shoes = material('Ochre shoes', (.92, .34, .045))
head = material('Neutral head', (.72, .61, .43))
floor = material('Floor', (.56, .60, .61))
riser = material('Contact surface', (.22, .32, .38))
stone = material('Base', (.74, .74, .67))


def box(center, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new('Edges', 'BEVEL')
    bevel.width, bevel.segments = .7, 3


def segment(a, b, radius, mat):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1, location=(a+b)/2)
    obj = bpy.context.object
    obj.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler()
    obj.scale = (radius, radius, ((b-a).length+radius)/2)
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()


box((0, 0, -12), (6000, 6000, 8), floor)
for index, (_, _, ground, hip, lx, lz, rx, rz) in enumerate(rows):
    root = Vector(((index-1)*184, 0, 0))
    box(root+Vector((0, 0, -4)), (166, 106, 8), stone)
    angle = math.radians(32)
    def local(x, y, z):
        return root + Vector((x*math.cos(angle)-y*math.sin(angle),
                              x*math.sin(angle)+y*math.cos(angle), z))
    if ground:
        box(local(lx+3, -10, ground/2), (40, 34, ground), riser)
    segment(local(0, 0, hip+5), local(3, 0, hip+59), 16, coat)
    segment(local(4, 0, hip+66), local(4, 0, hip+79), 10, head)
    segment(local(0, -8, hip), local(0, 8, hip), 12, pants)
    for side, x, z in [(-1, lx, lz), (1, rx, rz)]:
        pelvis, foot = local(0, 9*side, hip), local(x, 10*side, z)
        bend = math.sqrt(max(0, 45**2-(foot-pelvis).length_squared/4))
        knee = (pelvis+foot)/2 + (local(hip-z, 0, x)-root).normalized()*bend
        segment(pelvis, knee, 8, pants)
        segment(knee, foot, 6, pants)
        segment(local(x-6, 10*side, z-2), local(x+12, 10*side, z-2), 5, shoes)
        segment(local(3, 16*side, hip+48), local(3-12*x/31, 20*side, hip+21), 6, coat)
        segment(local(3-12*x/31, 20*side, hip+21), local(12-22*x/31, 20*side, hip-2), 5, coat)

bpy.ops.object.camera_add(location=(0, -950, 310))
camera = bpy.context.object
camera.rotation_euler = (Vector((0, 0, 78))-camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 575
camera.data.clip_end = 5000
scene.camera = camera
bpy.ops.object.light_add(type='SUN', location=(0, 0, 500))
sun = bpy.context.object
sun.rotation_euler = (.42, -.45, -.5)
sun.data.energy = 2.4
sun.data.angle = .19
scene.render.filepath = output
bpy.ops.render.render(write_still=True)
