"""Blender 4.3 background export and metric review cameras."""
from collections import defaultdict
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from art import scene, kit

PALETTE = {
    'plaster': (.73,.49,.27), 'stone': (.81,.68,.52), 'basalt': (.19,.16,.13),
    'tile': (.39,.18,.095), 'wood': (.115,.054,.027), 'glass': (.11,.19,.24),
    'iron': (.035,.038,.04), 'shutter': (.053,.135,.114), 'slat': (.083,.178,.14),
    'curtain': (.93,.83,.68), 'light': (1,.75,.43),
}
FACES = [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]


def boxes(name, parts, mat, collection):
    vertices, faces = [], []
    for part in parts:
        start = len(vertices)
        for i in range(8):
            vertices.append(tuple(c+(.5 if i & (1<<k) else -.5)*part.size[k]
                                  for k,c in enumerate(part.center)))
        faces.extend(tuple(start+i for i in f) for f in FACES)
    obj = scene.geometry(name, vertices, faces, mat, collection)
    mesh = obj.data
    uv = mesh.uv_layers.new(name='Metric')
    for face in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        for index in face.loop_indices:
            v = mesh.vertices[mesh.loops[index].vertex_index].co
            uv.data[index].uv = (v.y if axis == 0 else v.x, v.y if axis == 2 else v.z)
    return obj


def finish(key, color):
    mat = scene.material(key, color)
    shader = mat.node_tree.nodes['Principled BSDF']
    if key == 'light':
        shader.inputs['Emission Color'].default_value = (*color,1)
        shader.inputs['Emission Strength'].default_value = 6
    if key == 'glass':
        shader.inputs['Roughness'].default_value = .14
        shader.inputs['Transmission Weight'].default_value = .72
        shader.inputs['Base Color'].default_value = (.79,.89,.91,1)
    if key == 'iron':
        shader.inputs['Metallic'].default_value = .84
        shader.inputs['Roughness'].default_value = .33
    return mat


def main(out):
    out.mkdir(exist_ok=True)
    data = kit.config()
    pieces = kit.generate(data)
    sc = scene.setup()
    collection = bpy.data.collections.new('Girona 439865576')
    sc.collection.children.link(collection)
    by_slot = defaultdict(list)
    for piece in pieces:
        by_slot[piece.slot].append(piece)
    for slot, parts in by_slot.items():
        obj = boxes('Front_'+slot, parts, finish(slot,PALETTE[slot]), collection)
        bevel = obj.modifiers.new('Stone and joinery edges','BEVEL')
        bevel.width = .004 if slot in ('slat','iron','glass') else .012
        bevel.segments = 2
    a,b = [Vector((*p,0)) for p in data['edge']]
    direction = (b-a).normalized()
    inward = Vector((-direction.y,direction.x,0))
    width = (b-a).length
    angle = math.atan2(direction.y,direction.x)

    def world(x,y,z):
        return a+direction*x+inward*y+Vector((0,0,z))

    for k, text in data['shops'].items():
        x = (int(k)+.5)*width/data['bays']
        font = bpy.data.curves.new(text,'FONT')
        font.body = text
        font.align_x = 'CENTER'
        font.align_y = 'CENTER'
        font.extrude = .006
        font.size = .27
        font.materials.append(bpy.data.materials['stone'])
        obj = bpy.data.objects.new('Sign '+k,font)
        collection.objects.link(obj)
        obj.rotation_euler.x = math.pi/2
        obj.location = (x,-.25,max(data['ground'])+3.65)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in collection.objects:
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(out/'Girona.fbx'), use_selection=True, axis_forward='-Y',
                             axis_up='Z', bake_anim=False, add_leaf_bones=False, mesh_smooth_type='FACE')
    report = dict(source=data, unit='metre', local_x=list(direction), local_y=list(inward), pivot=list(a),
                  collision=[p._asdict() for p in pieces if p.solid], counts={k:len(v) for k,v in by_slot.items()})
    (out/'kit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    bpy.ops.object.empty_add(location=a)
    pivot = bpy.context.object
    pivot.name = 'Frontage datum'
    pivot.rotation_euler.z = angle
    for obj in collection.objects:
        obj.parent = pivot

    def on_front(points):
        return all(abs((Vector(p)-a).dot(inward))<.01 and
                   -.01 <= (Vector(p)-a).dot(direction) <= width+.01 for p in points)
    scene.city(sc, on_front)
    for k in data['shops']:
        x = (int(k)+.5)*width/data['bays']
        bpy.ops.object.light_add(type='POINT', location=world(x,2.5,3.2))
        lamp = bpy.context.object.data
        lamp.energy = 100
        bpy.context.object.visible_camera = False
        bpy.context.object.visible_transmission = False
        lamp.color = (1,.64,.31)
        lamp.shadow_soft_size = .55
    sc.render.resolution_x = 900
    sc.render.resolution_y = 720
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Girona.blend'))
    scene.render(sc, out/'opposite.png', world(width/2,-26,1.62),world(width/2,0,11.8),26)
    scene.render(sc, out/'close.png', world(9,-7,2),world(14,0,3.7),32)
    wire = scene.material('Wireframe',(.9,.9,.9))
    nodes = wire.node_tree.nodes
    edge = nodes.new('ShaderNodeWireframe')
    edge.use_pixel_size = True
    edge.inputs[0].default_value = .75
    mix = nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (.85,.89,.96,1)
    mix.inputs[2].default_value = (.01,.015,.04,1)
    wire.node_tree.links.new(edge.outputs[0],mix.inputs[0])
    wire.node_tree.links.new(mix.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
    sc.view_layers[0].material_override = wire
    sc.cycles.samples = 3
    scene.render(sc, out/'wire.png', world(1,-13,7),world(8,0,8),31)


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
