"""Generate original URBANX skeletal walkers, verify FBX imports and pose the review."""
import csv
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

out, image, *preview = map(lambda p: Path(p).resolve(), sys.argv[sys.argv.index('--')+1:])
if len(preview) not in (0,1,2):
    raise ValueError('Expected output, image and optional portrait path or motion CSV with frame directory')
out.mkdir(parents=True, exist_ok=True)
with Path(__file__).with_name('rig_poses.csv').open(newline='') as stream:
    rows = list(csv.DictReader(stream))


def bones(index, pose, source=None):
    def xyz(row, keys):
        x, y, z = (float(row[k]) for k in keys)
        return Vector((y, -x, z))
    return [(r['bone'], int(r['parent']), xyz(r, 'xyz'), xyz(r, 'uvw'))
            for r in (rows if source is None else source) if int(r['variant']) == index and int(r['pose']) == pose]


FINISH = json.loads(Path(__file__).with_name('walker_finish.json').read_text(encoding='utf8'))


def material(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    shader = m.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*color, 1)
    slot = name.split('_')[-1]
    shader.inputs['Roughness'].default_value = FINISH.get(slot, .6)
    if slot in ('Coat', 'Denim'):
        shader.inputs['Sheen Weight'].default_value = .18
        noise = m.node_tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 360 if slot=='Coat' else 520
        noise.inputs['Detail'].default_value = 2
        bump = m.node_tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .32
        bump.inputs['Distance'].default_value = .085
        m.node_tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        m.node_tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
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

    def trim(slot, joint, points, radius):
        # Tapered raised seams, brows and lip contours in local coordinates.
        start = len(verts)
        for j, (x, f, z, size) in enumerate(points):
            if j == 0:
                dx, dz = points[1][0]-x, points[1][2]-z
            else:
                dx, dz = x-points[j-1][0], z-points[j-1][2]
            length = math.hypot(dx, dz)
            for k in range(8):
                t = math.tau*k/8
                d = size*radius*math.cos(t)/length
                verts.append((x-d*dz,-(f+size*radius*math.sin(t))*s,(z+d*dx)*s))
                weights.append({joint:1.})
                if j:
                    u,v=start+j*8+k,start+j*8+(k+1)%8
                    faces.append((u-8,v-8,v,u))
                    slots.append(slot)
        faces.extend([tuple(reversed(range(start,start+8))),tuple(range(len(verts)-8,len(verts)))])
        slots.extend([slot,slot])

    def glasses():
        for side in (-1, 1):
            points = []
            for i in range(25):
                t = math.tau*i/24
                x = 3.36+2.72*math.cos(t)
                points.append((side*x,10.75-.056*x*x,162.9+1.96*math.sin(t),1))
            trim(5,4,points,.17)
            trim(5,4,[(side*6.04,8.68,163.15,1),(side*7.5,1.1,163.3,1)],.19)
        trim(5,4,[(-.86,10.76,163.52,1),(0,10.95,163.71,1),(.86,10.76,163.52,1)],.155)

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
    jaw = [6.3,5.4,6.9][index]
    loft(2,4,[(152,2.9,4.3,4.2),(153.4,jaw*.72,6.5,3.2),(155.5,jaw,7.9,2.1),
              (159,7.1,9,1.1),(161.4,7.6,9.2,.7),(163.1,7.5,8.9,.45),
              (165,7.6,9.4,.35),(168,7.45,9.4,0),(172,6.7,8,0),(175,3,5,0)])
    loft(3,4,[(166.8,7.8,9.7,0),(171,8,10,0),(175,6,8,0),(177,3.4,5,0)])
    loft(2,4,[(159.2,.6,.74,10),(159.8,1.35,1.05,10.3),
              (160.5,1.07,1.28,10.5),(163.8,.62,.86,9.2),(165,.76,.45,9.1)])
    mouth = len(verts)
    trim(3,4,[(-2.25,9.62,157.2,.2),(-1.3,9.98,156.93,.78),
              (0,10.14,156.85,1),(1.3,9.98,156.93,.78),(2.25,9.62,157.2,.2)],.135)
    oval(2,4,0,9.89,156.48,1.85,.34,.31)
    for k in range(mouth,len(verts)):
        x = verts[k][0]
        corner = min(1.,(abs(x)/2.25)**2.2)
        weights[k] = {4:1.-corner, 20 if x<0 else 24:corner}
    for side in [-1,1]:
        oval(2,4,side*7.5,0,161,1.38,1.55,2.4)
        oval(2,4,side*7.8,1.15,161,.72,.5,1.4)
        oval(2,4,side*1.05,10.12,159.9,.59,.75,.55)
        oval(3,4,side*.87,10.78,159.64,.31,.14,.13)
        lid = 17 if side<0 else 21
        eye = len(verts)
        # Layer the iris and catchlight over a recessed ivory eye.
        oval(4,4,side*3.07,8.26,162.84,1.53,1.01,.75)
        oval(5,4,side*3.04,9.16,162.84,.55,.23,.56)
        oval(4,4,side*3.04-.14,9.38,163.03,.13,.055,.13)
        # Collapse the eye layers toward the lash line. Leave a narrow
        # gap to avoid degenerate faces when the lids meet.
        for k in range(eye,len(verts)):
            upper = min(1.,max(0.,.5+(verts[k][2]/s-162.84)/1.5))
            weights[k] = {lid:upper, lid+1:1.-upper}
        # Give every vertex in a lash ring the same influence. Its centre
        # descends with the lid while the dark contour retains its thickness.
        lashes = [(side*1.65,9.23,162.85,.32),(side*2.46,9.48,163.36,.91),
                  (side*3.06,9.51,163.49,1),(side*3.75,9.4,163.38,.81),
                  (side*4.6,8.86,162.96,.22)]
        start = len(verts)
        trim(3,lid,lashes,.13)
        for k in range(start,len(verts)):
            upper = .5+(lashes[(k-start)//8][2]-162.84)/1.5
            weights[k] = {lid:upper, lid+1:1.-upper}
        trim(3,lid+2,[(side*1.63,9.52,164.66,.4),(side*2.8,9.21,164.97,1),
                  (side*3.8,8.49,165,.94),(side*5.25,7.1,164.65,.12)],.28)
        oval(3,4,side*7,-1,165,1.1,4.5,3)
    if index==0:
        loft(6,4,[(168,8.6,10.6,0),(172,8.7,10.8,0),(177,6,8,0),(179,2.8,4,0)])
        loft(6,4,[(167.5,9.2,11.1,0),(171,9.2,11.1,0)])
        for n in range(36):
            t=math.tau*n/36
            loft(6,4,[(167.56,.12,.12,11.08*math.sin(t)),
                      (169.25,.24,.24,11.08*math.sin(t)),
                      (170.94,.12,.12,11.08*math.sin(t))],9.18*math.cos(t))
        loft(0,3,[(143,10,9,1),(147,9,9,0),(149,7,7,0)])
    elif index==1:
        oval(3,4,0,-9,172,5.7,5.7,5.6)
        for n in range(5):
            oval(3,4,1.95*(n-2),7.45-.45*abs(n-2),169.7+.43*n,2.58,2.9,3.45)
        loft(6,3,[(141,9,9,1),(146,10,10,1),(150,7,7,0)])
    else:
        glasses()
        for n in range(6):
            oval(3,4,2.15*(n-2.5),7.3-.53*abs(n-2.5),169.9+math.sin(n*.9),2.5,3.1,3.65)
        loft(3,4,[(151.3,3.1,4.6,4.5),(152.6,5.3,5.8,4.1),
                  (154.6,6.9,6.1,4.1),(156.1,6.9,5.9,4.0)])
        for side in [-1,1]:
            oval(3,4,side*6.16,3.2,157.3,1.05,2.55,3.75)
        loft(0,3,[(144,9,9,0),(151,8,8,0)])
    loft(6 if index!=1 else 4,2,[(hem+2,.55,1,12),(114,.55,1,11.4),
                                 (130,.55,1,14),(140,.55,1,11),(146,.55,1,8)])
    # Raised zipper pull, pocket piping and ribbing use the existing slots.
    oval(5,2,0,12.6,136,1.08,.54,1.96)
    oval(4,2,0,13.07,136,.44,.21,.85)
    for side in (-1,1):
        trim(6,2,[(side*8*w,12.05,125,.55),(side*8.6*w,11.4,123,1),
                  (side*11*w,8.95,115,1),(side*12*w,8.66,111,.55)],.42)
        if index==2:
            trim(6,2,[(side*2.8*w,13.6,131,.8),(side*8*w,12.6,131,1),
                      (side*13*w,10.2,131,.8)],.42)
    for i, side in enumerate([-1,1]):
        k = 5+6*i
        x, shoulder = 10*side,20*side*w
        loft(1,k,[(8,5.3,6,0),(14,5.8,6,0),(32,6.3,7,-1),(47,6,6.8,0),
                  (51,6.5,7,0),(55,6.6,7,0),(76,8.5,9.4,0),(92,9,10,0),(97,8,9,0)],
             x,blend=(k+1,51,12))
        loft(4,k+2,[(0,5.8,13,6),(2.6,6,13.2,6)],x)
        loft(5 if index!=1 else 4,k+2,[(2,6,13,6),(5,6,12.5,6),(8,5.4,9,3),(11,5.1,6,0)],x)
        loft(0,k+3,[(86,4.5,4.5,0),(90,5,5,0),(108,5.8,5.7,0),(111,6,6,0),
                    (115,6.3,6.1,0),(135,6.7,7,0),(141,5.8,6,0),(143,4.5,5,0),(144.5,1.8,2.5,0)],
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
    assert len(rig.data.bones)==25 and len(mesh.data.materials)==7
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
    # Measure skinned FBX vertices in the moving head's reference frame.
    # This catches bad weights even if the bones themselves move correctly.
    def face(sample):
        pose(index,rig,sample)
        head=rig.pose.bones['head']
        inverse=head.bone.matrix_local @ head.matrix.inverted()
        evaluated=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return [inverse @ v.co for v in evaluated.data.vertices]

    smiling, alert = face(2), face(4)
    for side in ('l','r'):
        def weighted(names, minimum=0.):
            indices={mesh.vertex_groups[name+'_'+side].index for name in names}
            return [v.index for v in mesh.data.vertices
                    if any(g.group in indices and g.weight>minimum for g in v.groups)]
        # Separate the dark lashes from the eye layers for the aperture check.
        lash_slot=next(i for i,m in enumerate(mesh.data.materials) if m.name.endswith('_Hair'))
        hairs={v for p in mesh.data.polygons if p.material_index==lash_slot for v in p.vertices}
        layers=set(weighted(('lid_upper','lid_lower')))
        eyes=layers-hairs
        lashes=layers & hairs
        assert eyes
        def aperture(points):
            heights=[points[i].z for i in eyes]
            return max(heights)-min(heights)
        assert aperture(smiling)>1.3 and aperture(alert)<.13, (index,side,aperture(alert))
        assert lashes and max(alert[i].z for i in lashes)-min(alert[i].z for i in lashes)>.21
        assert min(alert[i].y for i in lashes)<min(alert[i].y for i in eyes)-.1
        brow,lip=weighted(('brow',)),weighted(('lip',),.85)
        assert brow and min(alert[i].z-smiling[i].z for i in brow)>.75
        assert lip and min(smiling[i].z-alert[i].z for i in lip)>.78
        print('Eye height cm',index,side,round(aperture(smiling),3),round(aperture(alert),3))
    print('Verified FBX',index,len(mesh.data.vertices),'vertices')


def pose(index, obj, sample=1, source=rows):
    yaw = next(float(r['yaw']) for r in source if int(r['variant'])==index and int(r['pose'])==sample)
    for (_, _, start, end), (name, parent, a, b) in zip(bones(index,0), bones(index,sample,source)):
        bone = obj.pose.bones[name]
        rest = bone.bone
        delta = (end-start).rotation_difference(b-a)
        if name=='head':
            delta = Matrix.Rotation(yaw, 3, 'Z').to_quaternion() @ delta
            head_rotation = delta
        elif parent==4:
            delta = head_rotation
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
walkers=[]
for variant in range(3):
    armature, body = character(variant)
    walkers.append(armature)
    pose(variant,armature,2)
    armature.location.x = (variant-1)*61
    armature.rotation_euler.z = [-.03,-.11,.07][variant]
scene = bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=48
scene.cycles.use_denoising=False
scene.render.resolution_x,scene.render.resolution_y=1280,740
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=94
scene.world=bpy.data.worlds.new('Daylight')
scene.world.color=(.55,.65,.8)
bpy.ops.mesh.primitive_plane_add(size=4000)
bpy.context.object.data.materials.append(material('Paving',(.37,.41,.4)))
bpy.ops.object.camera_add(location=(0,-640,169))
cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,142))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=184
cam.data.clip_end=5000
scene.camera=cam
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.rotation_euler=(.54,-.52,-.35)
sun.data.energy=3
sun.data.angle=.13
scene.render.filepath=str(image)
bpy.ops.render.render(write_still=True)


def expression_review(path):
    # Three poses of the same face at the same scale. Stagger the rigs in
    # depth to separate shoulders without changing the orthographic view.
    for obj in list(scene.objects):
        if obj.type in {'MESH','ARMATURE'}:
            obj.hide_render=True
    for column,sample in enumerate((3,2,4)):
        rig,_=character(0)
        pose(0,rig,sample)
        rig.location=((column-1)*36.,(column-1)*40.,0.)
        # Match the viewing angle so the expression is easy to compare.
        row=next(r for r in rows if int(r['variant'])==0 and int(r['pose'])==sample)
        rig.rotation_euler.z=-float(row['yaw'])
    cam.location=(0,-600,160)
    cam.rotation_euler=Vector((0,1,0)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=108.
    sun.data.angle=.32
    scene.render.resolution_x,scene.render.resolution_y=1440,600
    scene.cycles.samples=72
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


if len(preview)==1:
    expression_review(preview[0])
elif preview:
    csv_path, directory = preview
    directory.mkdir(parents=True, exist_ok=True)
    with csv_path.open(newline='') as stream:
        poses = {}
        for row in csv.DictReader(stream):
            poses.setdefault((int(row['variant']), int(row['pose'])), []).append(row)
    if len(poses)!=360 or any(len(group)!=25 for group in poses.values()):
        raise ValueError('Expected 120 samples for each of the three 25-bone walkers')
    scene.cycles.samples=6
    scene.cycles.max_bounces=2
    scene.render.resolution_x,scene.render.resolution_y=800,464
    for frame in range(120):
        for i, walker in enumerate(walkers):
            pose(i,walker,frame,poses[i,frame])
        scene.render.filepath=str(directory/f'{frame:04d}.jpg')
        bpy.ops.render.render(write_still=True)
