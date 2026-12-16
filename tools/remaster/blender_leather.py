"""Claret leather sample with recessed stitching for a Cycles projection bake."""
from math import cos, pi, sin, exp
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_worktop import bake, receiver

SCENE = 'Leather sample'
SPAN = .54


def leather():
    mat = bpy.data.materials.new('Oxblood • hand rubbed')
    mat.use_nodes = True
    mat['cavity'] = .97
    tree = mat.node_tree
    link = tree.links.new

    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (x, y)
        return n

    def math(op, a, b, x, y):
        n = node('Math', x, y)
        n.operation = op
        for i, item in enumerate((a, b)):
            if isinstance(item, float):
                n.inputs[i].default_value = item
            else:
                link(item, n.inputs[i])
        return n.outputs[0]

    p = node('NewGeometry', -1550, 190).outputs['Position']
    pore = node('TexVoronoi', -1280, -310)
    pore.feature = 'DISTANCE_TO_EDGE'
    pore.inputs['Scale'].default_value = 309.
    link(p, pore.inputs['Vector'])
    mottling = node('TexNoise', -1280, 25)
    fiber = node('TexNoise', -1280, -620)
    for n, scale in ((mottling, 55.), (fiber, 815.)):
        link(p, n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 4.
    grain = math('ADD', pore.outputs['Distance'], fiber.outputs['Fac'], -960, -345)
    height = node('Bump', -310, -325)
    height.inputs['Distance'].default_value = .00047
    height.inputs['Strength'].default_value = .36
    link(grain, height.inputs['Height'])

    # The leather lightens and smooths on the edges and across the seat.
    wear = node('Attribute', -1180, 450)
    wear.attribute_name = 'Patina'
    dye = math('ADD', math('MULTIPLY', mottling.outputs['Fac'], .45, -929, 154),
               math('MULTIPLY', wear.outputs['Fac'], .58, -927, 414), -695, 265)
    shade = math('ADD', dye, math('MULTIPLY', grain, .31, -695, 0), -485, 178)
    ramp = node('ValToRGB', -260, 294)
    stops = ramp.color_ramp.elements
    stops[0].position = .19
    # Faded blue shipboard upholstery, lighter in the worn high spots.
    stops[0].color = (.029, .054, .091, 1)
    stops[1].position = .96
    stops[1].color = (.18, .265, .327, 1)
    stops.new(.58).color = (.067, .113, .177, 1)
    link(shade, ramp.inputs[0])
    rough = node('MapRange', -183, 24)
    rough.inputs[1].default_value, rough.inputs[2].default_value = .21, .94
    rough.inputs[3].default_value, rough.inputs[4].default_value = .56, .31
    link(shade, rough.inputs[0])
    bsdf = tree.nodes['Principled BSDF']
    bsdf.location = (130, 175)
    link(ramp.outputs[0], bsdf.inputs['Base Color'])
    link(rough.outputs[0], bsdf.inputs['Roughness'])
    link(height.outputs[0], bsdf.inputs['Normal'])
    return mat


def tooling():
    scene = bpy.data.scenes.new(SCENE)
    def mesh(name, verts, faces, mat):
        data = bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        data.materials.append(mat)
        for f in data.polygons:
            f.use_smooth = True
        scene.collection.objects.link(bpy.data.objects.new(name, data))
        return data

    # Full leather sample. Lower the seam bed and press the leather around
    # each line of stitches. The outer margin rolls onto the cushion sides.
    count = 288
    pitch = SPAN / 48
    def height(d):
        return .007 - .00145*exp(-((d-.036)/.003)**2) + .00072*exp(-((d-.044)/.005)**2)
    verts, faces, fade = [], [], []
    for j in range(count+1):
        y = j*SPAN/count
        for i in range(count+1):
            x = i*SPAN/count
            d = min(x, y, SPAN-x, SPAN-y)
            roll = exp(-((d-.056)/.035)**2)
            rub = exp(-((x-.28)/.19)**2 - ((y-.175)/.15)**2)
            fade.append(.41*roll + .26*rub)
            verts.append((x, y, height(d)))
            if i and j:
                k = len(verts)-1
                faces.append((k-count-2, k-count-1, k, k-1))
    data = mesh('Creased hide', verts, faces, leather())
    data.attributes.new('Patina', 'FLOAT', 'POINT').data.foreach_set('value', fade)

    linen = bpy.data.materials.new('Waxed saddle thread')
    linen.use_nodes = True
    linen['cavity'] = .89
    tree = linen.node_tree
    bsdf = tree.nodes['Principled BSDF']
    for kind, socket, value, y in [('RGB', 'Base Color', (.36,.365,.297,1), 280),
                                   ('Value', 'Roughness', .66, -90)]:
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (-450, y)
        n.outputs[0].default_value = value
        tree.links.new(n.outputs[0], bsdf.inputs[socket])
    verts, faces = [], []
    for edge in range(4):
        for lane in (.032, .040):
            for i in range(4,44):
                x = (i+.5)*pitch
                start = len(verts)
                for t in range(11):
                    u = (t-5)*.00082
                    for j in range(8):
                        angle = j*pi/4
                        a, b = x+u, lane+.00088*cos(angle)
                        for _ in range(edge):
                            a,b = SPAN-b,a
                        verts.append((a, b, height(lane)+.00073+.00088*sin(angle)-.0022*(u/.0041)**4))
                        if t:
                            k = start + 8*(t-1)
                            l = (j+1)%8
                            faces.append((k+j,k+l,k+8+l,k+8+j))
    mesh('Double saddle stitch', verts, faces, linen)
    receiver(scene, SPAN, SPAN)


if __name__ == '__main__':
    bake(Path(sys.argv[sys.argv.index('--')+1]), SCENE, (1536, 1536), 'rs_hide')
