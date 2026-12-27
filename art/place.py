"""Linked review proxies, selected by OSM location only. No species claims."""
from pathlib import Path
import sys
import json
import math
import random
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from art import scene, kit, build

out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(out/'dry.blend'))
sc = bpy.context.scene
sc.render.resolution_x = 800
sc.render.resolution_y = 530
sc.cycles.samples = 12
inventory = json.loads(Path(__file__).with_name('placements.json').read_bytes())
review = bpy.data.collections.new('Excluded objects - enable in viewport to inspect')
sc.collection.children.link(review)
review.hide_render = True
review.hide_viewport = True
props = bpy.data.collections.new('OSM placements - authored proxy shapes')
sc.collection.children.link(props)


def stock(name, dims, color):
    mesh = build.boxes(name,[kit.Box(name,name,c,d,False) for c,d in dims],
                       scene.material(name,color),props)
    data = mesh.data
    bpy.data.objects.remove(mesh,do_unlink=True)
    return data


wood = (.29,.16,.078)
iron = (.085,.09,.105)
stockroom = {
    'bench':stock('Bench',[((0,0,.46),(1.75,.5,.075)),((0,.23,.72),(1.75,.065,.42))]+
                  [((x,0,.23),(.095,.44,.46)) for x in (-.65,.65)],wood),
    'waste_basket':stock('Bin',[((0,0,.42),(.43,.45,.84)),((0,0,.98),(.5,.51,.05))],iron),
    'bicycle_parking':stock('Rack',[((0,y,.81),(.85,.055,.055)) for y in (-.6,0,.6)]+
                            [((x,y,.4),(.055,.055,.8)) for x in (-.4,.4) for y in (-.6,0,.6)],iron)
}
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.135,depth=4.6)
trunk = bpy.context.object.data
trunk.materials.append(scene.material('Bark',(.13,.08,.046)))
bpy.data.objects.remove(bpy.context.object,do_unlink=True)
crowns = []
for i in range(4):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1)
    mesh = bpy.context.object.data
    randomizer = random.Random(i)
    for vertex in mesh.vertices:
        vertex.co *= randomizer.uniform(.84,1.16)
    mesh.materials.append(scene.material('Unknown canopy '+str(i),(.09+.02*i,.21+.03*i,.05)))
    crowns.append(mesh)
    bpy.data.objects.remove(bpy.context.object,do_unlink=True)

for row in inventory['rows']:
    dest = review if row['exclude'] else props
    p = Vector(row['enu'])
    seed = kit.variant(row['id'],'placement')
    rng = random.Random(seed)

    def instance(mesh,offset):
        obj = bpy.data.objects.new(row['id'],mesh)
        dest.objects.link(obj)
        obj.location = p+Vector(offset)
        obj['reasons'] = ','.join(row['exclude'])
        obj['status'] = 'proxy, survey required'
        return obj

    if row['kind']!='tree':
        instance(stockroom[row['kind']],(0,0,0)).rotation_euler.z = math.pi/4
        continue
    instance(trunk,(0,0,2.3))
    crown = instance(crowns[seed%4],(0,0,5))
    radius = row['assumed_canopy_radius_m']
    crown.scale = (radius,radius*.93,radius*1.18)
    crown.rotation_euler.z = rng.random()*math.tau
    phase = rng.random()*math.tau
    for frame in range(1,122,5):
        crown.rotation_euler.y = .022*math.sin(phase+math.tau*(frame-1)/60)
        crown.keyframe_insert(data_path='rotation_euler',index=1,frame=frame)
sc.frame_end = 120
sc.frame_set(1)
pos,focus = (-1,-1,1.64),(-25,1,7)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'placements.blend'))
scene.render(sc,out/'street.png',pos,focus,24)
