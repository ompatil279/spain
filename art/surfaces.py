"""Physical controls for the authored Blender review. No scanned textures."""
import bpy
from mathutils import Vector

# perceptual roughness, metal fraction, relief in metres, noise frequency per metre
PRESETS = {
    'plaster': (.81,0,.0017,14), 'stone': (.68,0,.002,5), 'basalt': (.56,0,.0015,9),
    'glass': (.055,0,0,2), 'iron': (.37,.87,.0003,20), 'wood': (.52,0,.00065,4),
    'shutter': (.57,0,.0006,8), 'tile': (.49,0,.002,6), 'road': (.84,0,.003,45),
    'crossing': (.64,0,.001,38), 'shared': (.72,0,.003,12), 'pavement': (.76,0,.004,15),
    'ground': (.79,0,.002,12), 'curb': (.72,0,.003,8), 'ramp': (.76,0,.002,12),
}


def apply(mat, wet):
    name = mat.name.split('.')[0]
    if name not in PRESETS:
        return
    rough, metal, relief, scale = PRESETS[name]
    tree = mat.node_tree
    tree.nodes.clear()
    link = tree.links.new

    def node(kind, label, x, y):
        item = tree.nodes.new('ShaderNode'+kind)
        item.label = item.name = label
        item.location = x, y
        return item

    def control(key, value, x, y):
        item = node('Value', key, x, y)
        item.outputs[0].default_value = value
        return item.outputs[0]

    def op(key, operation, a, b, x, y):
        item = node('Math', key, x, y)
        item.operation = operation
        for i, src in enumerate((a,b)):
            if isinstance(src, (float,int)):
                item.inputs[i].default_value = src
            else:
                link(src,item.inputs[i])
        return item.outputs[0]

    shader = node('BsdfPrincipled', 'Surface', 1030, 200)
    output = node('OutputMaterial', 'Output', 1350, 200)
    link(shader.outputs[0],output.inputs[0])
    base = node('RGB', 'Base colour', -220, 740)
    base.outputs[0].default_value = mat.diffuse_color
    metalness = control('Metallic',metal,770,-650)
    link(metalness, shader.inputs['Metallic'])
    dry = control('Roughness',rough,-640,-210)
    if name == 'glass':
        base.outputs[0].default_value = (.96,.985,1,1)
        shader.inputs['Transmission Weight'].default_value = .97
        shader.inputs['IOR'].default_value = 1.48
        link(base.outputs[0],shader.inputs['Base Color'])
        link(dry,shader.inputs['Roughness'])
        return
    coord = node('TexCoord','Metric coordinates',-1550,510)
    vector = node('VectorMath','Grain direction',-1300,550)
    vector.operation = 'MULTIPLY'
    vector.inputs[1].default_value = (13,13,1) if name in ('wood','shutter') else (1,1,1)
    link(coord.outputs['Object'],vector.inputs[0])
    grain = node('TexNoise','Grain',-1020,730)
    grain.inputs['Scale'].default_value = scale
    grain.inputs['Detail'].default_value = 4
    link(vector.outputs[0],grain.inputs['Vector'])
    stain = node('TexNoise','Drainage and weathering',-1030,240)
    stain.noise_dimensions = '4D'
    stain.inputs['W'].default_value = sum(map(ord,name))*.037
    stain.inputs['Scale'].default_value = .77
    stain.inputs['Detail'].default_value = 3
    link(coord.outputs['Object'],stain.inputs['Vector'])
    amount = control('Wetness',wet,-1050,-200)
    film = op('Water film','MULTIPLY',amount,stain.outputs['Fac'],-720,120)
    loss = op('Roughness drop','MULTIPLY',film,.68,-430,30)
    r = op('Wet response','SUBTRACT',dry,loss,-190,-40)
    link(op('Minimum roughness','MAXIMUM',r,.21,160,-40),shader.inputs['Roughness'])
    dark = op('Damp absorption','MULTIPLY',film,.46,-430,260)
    detail = op('Grain contrast','MULTIPLY_ADD',grain.outputs['Fac'],.28,-710,520)
    detail.node.inputs[2].default_value = .74
    tint = op('Value','SUBTRACT',detail,dark,-160,410)
    ao = control('Ambient occlusion gain',1,-150,200)
    factor = op('Occlusion','MULTIPLY',tint,ao,100,360)
    bump_in = grain.outputs['Fac']
    if name in ('tile','shared','pavement','ground'):
        brick = node('TexBrick','Paving joints',-670,1120)
        brick.inputs['Scale'].default_value = 1
        brick.inputs['Brick Width'].default_value = .4
        brick.inputs['Row Height'].default_value = .2
        brick.inputs['Mortar Size'].default_value = .003
        brick.inputs['Mortar Smooth'].default_value = .002
        link(coord.outputs['Object'],brick.inputs['Vector'])
        gap = op('Recess','MULTIPLY',brick.outputs['Fac'],.55,-350,1050)
        bump_in = op('Joint height','SUBTRACT',bump_in,gap,-120,970)
        factor = op('Joint shadow','SUBTRACT',factor,gap,310,810)
    rgb = node('MixRGB','Albedo',630,530)
    rgb.blend_type = 'MULTIPLY'
    rgb.inputs[0].default_value = 1
    link(base.outputs[0],rgb.inputs[1])
    link(factor,rgb.inputs[2])
    link(rgb.outputs[0],shader.inputs['Base Color'])
    normal = node('Bump','Micro relief',650,-100)
    link(control('Normal strength',.48,350,-220),normal.inputs['Strength'])
    link(control('Height m',relief,350,-380),normal.inputs['Distance'])
    link(bump_in,normal.inputs['Height'])
    link(normal.outputs[0],shader.inputs['Normal'])


def set_wet(amount):
    for mat in bpy.data.materials:
        if mat.use_nodes and mat.node_tree.nodes.get('Wetness'):
            mat.node_tree.nodes['Wetness'].outputs[0].default_value = amount
