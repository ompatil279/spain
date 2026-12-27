"""Match three fixed cameras using the same solar calculation as Unreal."""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from art import scene, surfaces

out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(out/'placements.blend'))
sc = bpy.context.scene
sc.render.resolution_x=768
sc.render.resolution_y=512
sc.cycles.samples=16
source = next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN')
# Material slots per six-face window box keep adjacent homes independently lit.
curtains = bpy.data.objects['Front_curtain']
lit = bpy.data.materials['curtain'].copy()
lit.name = 'Authored apartment light'
lit.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.57,.24,1)
curtains.data.materials.append(lit)
for poly in curtains.data.polygons:
    if poly.center.z>5 and (poly.index//6*23+9)%11 < 4:
        poly.material_index=1
records = (out/'sun.txt').read_text().splitlines()
for name,line in zip(('0730','1400','2115'),records,strict=True):
    utc,az,alt=map(float,line.split())
    a,h=math.radians(az),math.radians(alt)
    source.rotation_euler=Vector((-math.sin(a)*math.cos(h),-math.cos(a)*math.cos(h),-math.sin(h))).to_track_quat('-Z','Y').to_euler()
    dusk = name=='2115'
    lit.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.5 if dusk else 0
    source.data.energy = .7 if dusk else 5
    source.data.color = (1,.55,.27) if alt<15 else (1,.91,.79)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .30 if dusk else .85
    surfaces.set_wet(.9 if dusk else 0)
    for lamp in sc.objects:
        if lamp.type=='LIGHT' and lamp.data.type=='POINT':
            lamp.data.energy=190 if dusk else 70
    scene.render(sc,out/(name+'.png'),(-1,-1,1.64),(-25,1,7),24)
