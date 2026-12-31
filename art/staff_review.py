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
    if len(args)==4:
        with open(args[3],newline='') as f:
            pickup=[tuple(map(float,v)) for key,*v in csv.reader(f) if key==label]
        if len(pickup)!=6:
            raise ValueError('incomplete pickup model')
        for i,(cylinder,dx,dy,dz,w,d,h,r,g,b) in enumerate(pickup):
            location=(x+dx/100,y-dy/100,z+counter.size[2]/2+dz/100)
            if cylinder:
                bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.5,depth=1,location=location)
            else:
                bpy.ops.mesh.primitive_cube_add(size=1,location=location)
            obj=bpy.context.object
            obj.scale=(w/100,d/100,h/100)
            obj.data.materials.append(scene.material(f'{label} pickup {i}',(r,g,b)))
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
    if len(args)==5 and label==args[2]:
        # Review a waiting pair using the same stationary pose as the runtime.
        with open(args[3],newline='') as f:
            visitors=[(int(idx),float(u),float(v)) for key,tick,idx,u,v,action in csv.reader(f)
                      if key==label and int(tick)==(150 if label=='cafe' else 340)]
        with open(args[4],newline='') as f:
            idle=[tuple(map(float,v)) for key,*v in csv.reader(f) if key==label]
        if len(visitors)!=2 or len(idle)!=13:
            raise ValueError('expected two stationary customers')
        for idx,u,v in visitors:
            def customer(a,b,c):
                return Vector((counter.center[0]+(u+b)/100,y-(v-a)/100,floor+c/100))
            coat=scene.material(f'Customer {idx}',(.64,.29,.08) if idx==0 else (.17,.34,.41))
            for i,(ax,ay,az,bx,by,bz,r) in enumerate(idle):
                a,b=customer(ax,ay,az),customer(bx,by,bz)
                bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=(a+b)/2)
                mesh=bpy.context.object
                mesh.rotation_euler=(b-a).to_track_quat('X','Z').to_euler()
                mesh.scale=((b-a).length/2+r/200,r/100,r/100)
                mesh.data.materials.append(skin if i==1 else coat if i==0 or (i>=3 and (i-3)%5>=3) else trousers)
                for poly in mesh.data.polygons:
                    poly.use_smooth=True
    bpy.ops.object.light_add(type='AREA',location=(x,2.45,floor+3.07))
    light=bpy.context.object.data
    light.energy=115
    light.size=1.2
    light.color=(1,.76,.54)
    if label==args[2]:
        if len(args)==5:
            cx=counter.center[0]
            scene.render(sc,Path(args[1]),(cx-1.37,.41,floor+1.68),(cx+.02,2.17,floor+1.17),19)
        elif len(args)==4:
            cx,cy,_=counter.center
            height=floor+(1.43 if label=='cafe' else .98)
            scene.render(sc,Path(args[1]),(cx-.61,cy-1.09,floor+1.63),
                         (cx-.28,cy-.12,height+.09),33)
        else:
            scene.render(sc,Path(args[1]),(x-.60,.65,floor+1.65),(x,3.95,floor+1.32),24)
