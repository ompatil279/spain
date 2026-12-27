"""Open the authored corner and produce repeatable dry and damp diagnostic frames."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from art import scene, surfaces, kit

out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(out/'Girona.blend'))
sc = bpy.context.scene
for mat in bpy.data.materials:
    if mat.use_nodes:
        surfaces.apply(mat, 0)
a,b = [Vector((*p,0)) for p in kit.config()['edge']]
direction = (b-a).normalized()
normal = Vector((direction.y,-direction.x,0))
target = a+(b-a)*4.5/7+Vector((0,0,1.95))
sc.render.resolution_x = 560
sc.render.resolution_y = 420
sc.cycles.samples = 8
sc.cycles.max_bounces = 8
sc.cycles.transmission_bounces = 6
views = {}
for style, amount in [('dry',0),('damp',.85)]:
    surfaces.set_wet(amount)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(style+'.blend')))
    for d in (1,10,30):
        pos = target+normal*d
        key = style+str(d)
        focus = target+Vector((0,0,{1:-.2,10:1,30:8}[d]))
        views[key] = {'position':list(pos),'focus':list(focus),'lens_mm':30,'wetness':amount}
        scene.render(sc, out/(key+'.png'), pos, focus, 30)
views['material_nodes'] = {m.name:len(m.node_tree.nodes) for m in bpy.data.materials if m.use_nodes}
(out/'views.json').write_text(json.dumps(views,indent=2),encoding='utf8')
