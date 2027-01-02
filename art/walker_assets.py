"""Generate original URBANX skeletal walkers, verify FBX imports and pose the review."""
import csv
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

out, image = map(lambda p: Path(p).resolve(), sys.argv[sys.argv.index('--')+1:])
out.mkdir(parents=True, exist_ok=True)
with Path(__file__).with_name('rig_poses.csv').open(newline='') as stream:
    rows = list(csv.DictReader(stream))


def bones(index, pose):
    def xyz(row, keys):
        x, y, z = (float(row[k]) for k in keys)
        return Vector((y, -x, z))
    return [(r['bone'], int(r['parent']), xyz(r, 'xyz'), xyz(r, 'uvw'))
            for r in rows if int(r['variant']) == index and int(r['pose']) == pose]


def material(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    return m


def character(index):
    rig = bones(index, 0)
    profile = next(r for r in rows if int(r['variant']) == index)
    s, w = float(profile['scale']), float(profile['width'])
    arm = bpy.data.armatures.new('WalkerSkeleton')
    obj = bpy.data.objects.new('Armature', arm)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    for name, parent, a, b in rig:
        bone = arm.edit_bones.new(name)
        bone.head, bone.tail = a, b
        if parent >= 0:
            bone.parent = arm.edit_bones[rig[parent][0]]
    bpy.ops.object.mode_set(mode='OBJECT')
    verts, faces, slots, weights = [], [], [], []
    # Rings are (height, half-width, half-depth, forward shift). Blended
    # rows at elbows and knees share weights across the joint.
    def loft(slot, joint, rings, x=0, width=1, blend=None):
        start = len(verts)
        n = 20
        for j, (z, a, b, f) in enumerate(rings):
            weight = {joint: 1.}
            if blend:
                other, centre, span = blend
                t = min(1., max(0., .5+(centre-z)/span))
                weight = {joint: 1-t, other: t}
            for k in range(n):
                angle = math.tau*k/n
                verts.append((x+width*a*math.cos(angle), s*(b*math.sin(angle)-f), z*s))
                weights.append(weight)
                if j:
                    u, v = start+j*n+k, start+j*n+(k+1)%n
                    faces.append((u-n, v-n, v, u))
                    slots.append(slot)
        faces.extend([tuple(reversed(range(start,start+n))), tuple(range(len(verts)-n,len(verts)))])
        slots.extend([slot,slot])

    def oval(slot, joint, x, f, z, a, b, h):
        loft(slot, joint, [(z+h*math.sin(t/10*math.pi), a*math.cos(t/10*math.pi),
                           b*math.cos(t/10*math.pi), f) for t in range(-4,5)], x)

    colors = [('Coat', [(.024,.21,.23),(.69,.17,.04),(.06,.105,.21)][index]),
              ('Denim', [(.04,.06,.1),(.12,.18,.26),(.47,.33,.19)][index]),
              ('Skin', [(.49,.255,.14),(.27,.112,.065),(.67,.39,.255)][index]),
              ('Hair', [(.035,.016,.011),(.019,.012,.009),(.16,.13,.11)][index]),
              ('Ivory', (.86,.82,.68)), ('Shoe', (.038,.034,.04)),
              ('Accent', [(.83,.44,.065),(.96,.73,.4),(.14,.38,.38)][index])]
    loft(1,1,[(87,16,10,0),(95,18,12,0),(103,16,10,0)],width=w)
    hem = [101, 102, 101][index]
    loft(0,2,[(hem,18,12,0),(hem+3,18.4,12.5,0),(114,16,11,.5),
              (130,19,13,1),(140,21,11,0),(144,19,9,0),(148,7,7,0)],width=w)
    loft(2,3,[(144,6,6,0),(157,5,5,1)])
    loft(2,4,[(152,3,4,4),(154,5.8,7.5,2),(159,7.2,8.9,1),(166,7.6,9.3,0),
              (172,6.7,8,0),(175,3,5,0)])
    loft(3,4,[(166,7.8,9.7,0),(171,8,10,0),(175,6,8,0),(177,3.4,5,0)])
    oval(2,4,0,9.6,161,1.35,1.4,1.9)
    oval(3,4,0,9.3,157.4,2.2,.42,.28)
    for side in [-1,1]:
        oval(2,4,side*7.5,0,161,1.4,1.6,2.4)
        oval(3,4,side*3.1,9.1,163,1.15,.6,.55)
        oval(3,4,side*3.2,8.8,164.8,1.9,.42,.29)
        oval(3,4,side*7,-1,165,1.1,4.5,3)
    if index==0:
        loft(6,4,[(168,8.6,10.6,0),(172,8.7,10.8,0),(177,6,8,0),(179,2.8,4,0)])
        loft(6,4,[(167.5,9.2,11.1,0),(171,9.2,11.1,0)])
    elif index==1:
        oval(3,4,0,-9,172,5.7,5.7,5.6)
        loft(6,3,[(141,9,9,1),(146,10,10,1),(150,7,7,0)])
    else:
        oval(3,4,0,6.4,155,5.8,3.4,3.9)
        loft(0,3,[(144,9,9,0),(151,8,8,0)])
    loft(6 if index!=1 else 4,2,[(hem+2,.55,1,12),(114,.55,1,11.4),
                                 (130,.55,1,14),(140,.55,1,11),(146,.55,1,8)])
    for i, side in enumerate([-1,1]):
        k = 5+6*i
        x, shoulder = 10*side,20*side*w
        loft(1,k,[(8,5.3,6,0),(14,5.8,6,0),(32,6.3,7,-1),(47,6,6.8,0),
                  (51,6.5,7,0),(55,6.6,7,0),(76,8.5,9.4,0),(92,9,10,0),(97,8,9,0)],
             x,blend=(k+1,51,12))
        loft(4,k+2,[(0,5.8,13,6),(2.6,6,13.2,6)],x)
        loft(5 if index!=1 else 4,k+2,[(2,6,13,6),(5,6,12.5,6),(8,5.4,9,3),(11,5.1,6,0)],x)
        loft(0,k+3,[(86,4.5,4.5,0),(90,5,5,0),(108,5.8,5.7,0),(111,6,6,0),
                    (115,6.3,6.1,0),(135,6.7,7,0),(141,6,6,0),(145,3,3,0)],
             shoulder,blend=(k+4,111,12))
        loft(6 if index==1 else 0,k+4,[(85,4.6,4.6,0),(89,4.8,4.8,0)],shoulder)
        oval(2,k+5,shoulder,0,80,3.3,4.3,8)
        oval(2,k+5,shoulder-side*2,3,81,1.8,2.3,4)
    data = bpy.data.meshes.new('Streetwear')
    data.from_pydata(verts, [], faces)
    assert not data.validate()
    mesh = bpy.data.objects.new(f'SK_Walker{index}', data)
    bpy.context.collection.objects.link(mesh)
    for label, color in colors:
        data.materials.append(material(f'UX{index}_{label}', color))
    for poly, slot in zip(data.polygons, slots):
        poly.material_index = slot
        poly.use_smooth = len(poly.vertices)==4
    groups = [mesh.vertex_groups.new(name=r[0]) for r in rig]
    for vertex, influences in enumerate(weights):
        for group, value in influences.items():
            if value:
                groups[group].add([vertex],value,'REPLACE')
    mesh.parent = obj
    mesh.modifiers.new('Walker skin','ARMATURE').object = obj
    return obj,mesh


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length=.01


def verify(index, mesh, rig):
    assert len(rig.data.bones)==17 and len(mesh.data.materials)==7
    assert any(m.type=='ARMATURE' and m.object==rig for m in mesh.modifiers)
    assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in mesh.data.vertices)
    assert any(len(v.groups)>1 for v in mesh.data.vertices)
    for name, parent, a, _ in bones(index,0):
        bone=rig.data.bones[name]
        assert (bone.head_local-a).length<.02, (name,bone.head_local,a)
        if parent>=0:
            assert bone.parent.name==bones(index,0)[parent][0]
    # The FBX reader infers connected joints from coincident endpoints.
    # Pelvis translation must remain independent of the fixed ground root.
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    rig.data.edit_bones['pelvis'].use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    before = [v.co.copy() for v in mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    pose(index,rig)
    after = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
    assert len(after)==len(before)
    assert max((a.co-b).length for a,b in zip(after,before)) > 5
    assert all(math.isfinite(x) for v in after for x in v.co)
    pose(index,rig,2)
    initial = rig.pose.bones['head'].matrix.to_quaternion()
    contacts = [rig.pose.bones[name].head.copy() for name in ('foot_l','foot_r')]
    pose(index,rig,3)
    assert initial.rotation_difference(rig.pose.bones['head'].matrix.to_quaternion()).angle > .01
    for name, point in zip(('foot_l','foot_r'), contacts):
        assert (rig.pose.bones[name].head-point).length < .001
    print('Verified FBX',index,len(mesh.data.vertices),'vertices')


def pose(index, obj, sample=1):
    yaw = next(float(r['yaw']) for r in rows if int(r['variant'])==index and int(r['pose'])==sample)
    for (_, _, start, end), (name, _, a, b) in zip(bones(index,0), bones(index,sample)):
        bone = obj.pose.bones[name]
        rest = bone.bone
        delta = (end-start).rotation_difference(b-a)
        if name=='head':
            delta = Matrix.Rotation(yaw, 3, 'Z').to_quaternion() @ delta
        bone.matrix = Matrix.Translation(a) @ delta.to_matrix().to_4x4() @ rest.matrix_local.to_3x3().to_4x4()
        bpy.context.view_layer.update()
        assert (bone.head-a).length<.02, (name,bone.head,a)


for variant in range(3):
    reset()
    character(variant)
    path=str(out/f'SK_Walker{variant}.fbx')
    bpy.ops.export_scene.fbx(filepath=path,object_types={'ARMATURE','MESH'},add_leaf_bones=False,
                             bake_anim=False,axis_forward='-Y',axis_up='Z',use_custom_props=False)
    reset()
    bpy.ops.import_scene.fbx(filepath=path, use_anim=False)
    objects = bpy.context.scene.objects
    verify(variant,next(o for o in objects if o.type=='MESH'),next(o for o in objects if o.type=='ARMATURE'))

reset()
for variant in range(3):
    armature, body = character(variant)
    pose(variant,armature)
    armature.location.x = (variant-1)*100
    armature.rotation_euler.z = [-.48,.34,-.34][variant]
scene = bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=48
scene.cycles.use_denoising=False
scene.render.resolution_x,scene.render.resolution_y=1200,800
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=94
scene.world=bpy.data.worlds.new('Daylight')
scene.world.color=(.55,.65,.8)
bpy.ops.mesh.primitive_plane_add(size=4000)
bpy.context.object.data.materials.append(material('Paving',(.37,.41,.4)))
bpy.ops.object.camera_add(location=(0,-640,185))
cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,91))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=323
cam.data.clip_end=5000
scene.camera=cam
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.rotation_euler=(.54,-.52,-.35)
sun.data.energy=3
sun.data.angle=.13
scene.render.filepath=str(image)
bpy.ops.render.render(write_still=True)
