"""Reopen the standalone export and validate scale, UVs, material slots and sidecar."""
from pathlib import Path
import json
import sys
import bpy
from mathutils import Vector

out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
meta = json.loads((out/'kit.json').read_bytes())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(out/'Girona.fbx'))
objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
used = {slot.material.name for o in objects for slot in o.material_slots if slot.material}
assert set(meta['counts']) <= used, used
assert all(o.data.uv_layers for o in objects if o.name.startswith('Front_'))
points = [o.matrix_world @ Vector(p) for o in objects for p in o.bound_box]
extent = [max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
assert 21.2 < extent[0] < 21.3 and 25 < extent[2] < 26, extent
assert meta['unit'] == 'metre' and len(meta['collision']) > 0
print('Roundtrip:', len(objects), 'meshes', len(used), 'slots', extent, 'm')
