"""Render the authored walk-in interiors from the same kit used for staging."""
from collections import defaultdict
from math import dist
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from art import build, kit, scene

out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(exist_ok=True)
sc = scene.setup()
sc.render.resolution_x = 960
sc.render.resolution_y = 640
sc.cycles.samples = 96
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 94
sc.cycles.max_bounces = 5
data = kit.config()
groups = defaultdict(list)
for part in kit.generate(data):
    groups[part.slot].append(part)
for slot,parts in groups.items():
    obj = build.boxes(slot,parts,build.finish(slot,build.PALETTE[slot]),sc.collection)
    if slot == 'glass':
        obj.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1
    edge = obj.modifiers.new('Review bevel','BEVEL')
    edge.width = .005
    edge.segments = 2
for bay,label in [(0,'Cafe'),(4,'Books')]:
    t = (bay+.5)/data['bays']
    x = dist(*data['edge'])*t
    z = data['ground'][0]*(1-t)+data['ground'][1]*t
    bpy.ops.object.light_add(type='AREA',location=(x,2.45,z+3.07))
    light = bpy.context.object.data
    light.energy = 115
    light.size = 1.2
    light.color = (1,.76,.54)
    scene.render(sc,out/f'URBANX-{label}-31.jpg',(x-.51,.42,z+1.60),(x+.13,3.5,z+1.48),26)
