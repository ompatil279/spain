"""Render the exact offline staff skeleton and existing authored shop kit."""
import csv
from collections import defaultdict
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from art import build, kit, scene

args=sys.argv[sys.argv.index('--')+1:]
data=kit.config()
rows=defaultdict(list)
with open(args[0],newline='') as f:
    for label,*values in csv.reader(f):
        rows[label].append(tuple(map(float,values)))
if set(rows)!={'cafe','books'} or any(len(v)!=13 for v in rows.values()):
    raise ValueError('expected two 13-segment skeletons')
sc=scene.setup()
sc.render.resolution_x=900
sc.render.resolution_y=650
sc.cycles.samples=64
sc.cycles.max_bounces=5
sc.cycles.use_denoising=False
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=92
parts=kit.generate(data)
groups=defaultdict(list)
for part in parts:
    groups[part.slot].append(part)
for slot,items in groups.items():
    obj=build.boxes(slot,items,build.finish(slot,build.PALETTE[slot]),sc.collection)
    if slot=='glass':
        obj.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1
    bevel=obj.modifiers.new('Review edges','BEVEL')
    bevel.width=.005
    bevel.segments=2
for label in ('cafe','books'):
    counter,=[p for p in parts if p.group==label]
    x,y,z=counter.center
    x+=-.55 if label=='cafe' else 0
    floor=z-counter.size[2]/2
    skin=scene.material(label+' skin',(.43,.26,.17))
    jacket=scene.material(label+' uniform',(.17,.34,.41) if label=='cafe' else (.64,.29,.08))
    trousers=scene.material(label+' trousers',(.055,.073,.095))
    # UE actor's X faces the customer, local Y faces along the frontage.
    def world(a,b,c):
        return Vector((x-b/100,y+.8-a/100,floor+c/100))
    for i,(ax,ay,az,bx,by,bz,r) in enumerate(rows[label]):
        a,b=world(ax,ay,az),world(bx,by,bz)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=(a+b)/2)
        mesh=bpy.context.object
        mesh.name=f'{label} staff segment {i}'
        mesh.rotation_euler=(b-a).to_track_quat('X','Z').to_euler()
        mesh.scale=((b-a).length/2+r/200,r/100,r/100)
        mesh.data.materials.append(skin if i==1 else jacket if i==0 or (i>=3 and (i-3)%5>=3) else trousers)
        for poly in mesh.data.polygons:
            poly.use_smooth=True
    bpy.ops.object.light_add(type='AREA',location=(x,2.45,floor+3.07))
    light=bpy.context.object.data
    light.energy=115
    light.size=1.2
    light.color=(1,.76,.54)
    if label==args[2]:
        scene.render(sc,Path(args[1]),(x-.60,.65,floor+1.65),(x,3.95,floor+1.32),24)
