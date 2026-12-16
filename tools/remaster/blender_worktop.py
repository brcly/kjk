"""Editable worktop tooling and Cycles selected-to-active bake for KJK."""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
import numpy as np

WIDTH, DEPTH = 2.74, 1.032
SIZE = (2048, 768)
SCENE = 'Worktop tooling'


def finish(name, color, rough, metal, cavity, grain):
    """The same Principled inputs feed Blender's viewport and the KJK bake."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat['cavity'] = cavity
    tree = mat.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.location = (300, 180)
    def node(kind, x, y):
        item = tree.nodes.new('ShaderNode'+kind)
        item.location = x, y
        return item
    link = tree.links.new
    position = node('NewGeometry', -1130, 0).outputs['Position']
    stretch = node('VectorMath', -925, -130)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (1, 34, 1)
    link(position, stretch.inputs[0])
    clouds = node('TexNoise', -700, 240)
    brush = node('TexNoise', -700, -140)
    for tex, coord, scale in [(clouds, position, 5.), (brush, stretch.outputs[0], 19.)]:
        link(coord, tex.inputs['Vector'])
        tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = 5.
    mix = node('MixRGB', -480, 50)
    mix.inputs[0].default_value = .54
    link(clouds.outputs['Fac'], mix.inputs[1])
    link(brush.outputs['Fac'], mix.inputs[2])
    ramp = node('ValToRGB', -220, 300)
    for stop, factor, at in zip(ramp.color_ramp.elements, (1-grain, 1+grain), (.29, .71)):
        stop.position = at
        stop.color = (*[min(1., c*factor) for c in color], 1)
    link(mix.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs['Base Color'])
    roughness = node('MapRange', -190, 15)
    roughness.inputs[1].default_value = .29
    roughness.inputs[2].default_value = .71
    roughness.inputs[3].default_value = rough-.14
    roughness.inputs[4].default_value = rough+.14
    link(mix.outputs[0], roughness.inputs[0])
    link(roughness.outputs[0], bsdf.inputs['Roughness'])
    bump = node('Bump', 40, -270)
    bump.inputs['Strength'].default_value = .23
    bump.inputs['Distance'].default_value = .00028
    link(brush.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs[0], bsdf.inputs['Normal'])
    return mat


def build_tooling():
    scene = bpy.data.scenes.new(SCENE)
    root = scene.collection
    material = [
        finish('Satin nickel', (.395,.372,.329), .39,.58,1.,.33),
        finish('Phosphate recess', (.042,.048,.052), .67,.33,.54,.28),
        finish('Burnished collar', (.46,.475,.45), .27,.81,.95,.27),
        finish('Identification ochre', (.77,.36,.068), .48,.13,1.,.45),
        finish('Grip insert', (.094,.108,.119), .61,.20,.89,.37)]
    def solid(name, outline, z, depth, slot, edge):
        n = len(outline)
        points = [(x,y,h) for h in (z-depth, z) for x,y in outline]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        faces += [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], faces)
        mesh.materials.append(material[slot])
        obj = bpy.data.objects.new(name, mesh)
        root.objects.link(obj)
        if edge:
            mod = obj.modifiers.new('Machining radius', 'BEVEL')
            mod.width, mod.segments = edge, 5
        return obj
    def rect(name,x,y,w,d,z,slot,edge=.001):
        solid(name, [(x+a*w/2, y+b*d/2) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))],
              z,.008,slot,edge)
    rect('Joint bed', WIDTH/2,DEPTH/2,WIDTH+.02,DEPTH+.02,.002,1,0)
    for a,b in ((.005,1.049),(1.055,2.473),(2.479,WIDTH-.005)):
        rect('Face plate',(a+b)/2,.516,b-a,1.022,.008,0,.0038)
        for x in (a+.033,b-.033):
            for y in (.041,.991):
                for name,r,z,slot,steps in [('Counterbore',.017,.0084,1,48),
                                           ('Stud',.012,.010,2,48),('Hex socket',.005,.0103,1,6)]:
                    solid(name, [(x+r*cos(i*2*pi/steps), y+r*sin(i*2*pi/steps))
                                 for i in range(steps)],z,.006,slot,.001)
        for y in (.034,.047):
            rect('Scored line',(a+b)/2,y,b-a-.15,.003,.0084,1,.0006)
    rect('Grip surround',.553,.16,.79,.139,.009,2,.003)
    rect('Grip',.553,.16,.78,.129,.011,4,.003)
    for i in range(57):
        rect('Knurl',.195+i*.0128,.16,.005,.092,.0125,1,.0015)
    for i in range(26):
        rect('Service scale',2.584,.165+i*.028,.087 if i%5==0 else .049,.006,.0085,1)
    for x in (1.17,2.33):
        for i in range(4):
            rect('Index',x+i*.018,.082,.011,.028,.0086,3)
    receiver(scene, WIDTH, DEPTH)


def receiver(scene, width, depth):
    """Keep bake-only meshes in a separate scene, outside the room export."""
    root = scene.collection
    mesh = bpy.data.meshes.new('Projection plane')
    mesh.from_pydata([(0,0,0),(width,0,0),(width,depth,0),(0,depth,0)],[],[(0,1,2,3)])
    layer = mesh.uv_layers.new()
    for i,uv in enumerate(((0,0),(1,0),(1,1),(0,1))):
        layer.data[i].uv = uv
    target = bpy.data.objects.new('Bake receiver', mesh)
    root.objects.link(target)
    output = bpy.data.materials.new('Bake output')
    output.use_nodes = True
    mesh.materials.append(output)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = .025
    scene.render.bake.max_ray_distance = .03
    scene.render.bake.margin = 0


def bake(path, scene_name=SCENE, size=SIZE, prefix='rs_top'):
    """Read evaluated nodes from the saved document without changing the source file."""
    scene = bpy.data.scenes[scene_name]
    bpy.context.window.scene = scene
    layer = bpy.context.view_layer
    target = scene.objects['Bake receiver']
    tree = target.active_material.node_tree
    tex = tree.nodes.new('ShaderNodeTexImage')
    tree.nodes.active = tex
    mats = set()
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.select_set(True)
            if obj != target:
                mats.add(obj.active_material)
    layer.objects.active = target
    def render(kind):
        image = bpy.data.images.new(kind, *size, float_buffer=True, alpha=False)
        image.colorspace_settings.name = 'Non-Color'
        tex.image = image
        if 'FINISHED' not in bpy.ops.object.bake(type=kind):
            raise RuntimeError('Cycles bake failed')
        values = np.empty(size[0]*size[1]*4, dtype=np.float32)
        image.pixels.foreach_get(values)
        return values.reshape(size[1], size[0], 4)[..., :3]
    normal = render('NORMAL')
    for channel in ('color', 'rm'):
        for mat in mats:
            tree = mat.node_tree
            bsdf = tree.nodes['Principled BSDF']
            emission = tree.nodes.new('ShaderNodeEmission')
            tree.links.new(emission.outputs[0], tree.nodes['Material Output'].inputs[0])
            if channel == 'color':
                tree.links.new(bsdf.inputs['Base Color'].links[0].from_socket, emission.inputs[0])
            else:
                pack = tree.nodes.new('ShaderNodeCombineXYZ')
                tree.links.new(bsdf.inputs['Roughness'].links[0].from_socket, pack.inputs[0])
                pack.inputs[1].default_value = bsdf.inputs['Metallic'].default_value
                pack.inputs[2].default_value = mat['cavity']
                tree.links.new(pack.outputs[0], emission.inputs[0])
        if channel == 'color':
            color = render('EMIT').clip(0,1)**(1/2.2)
        else:
            rm = render('EMIT')
    def pixels(value):
        if not np.isfinite(value).all() or np.std(value[...,0]) < .001:
            raise ValueError('Invalid bake')
        return np.rint(value[::-1].clip(0,1)*255).astype('u1')
    np.savez_compressed(path, **{prefix: pixels(color), prefix+'_n': pixels(normal),
                                prefix+'_rm': pixels(rm)})


if __name__ == '__main__':
    bake(Path(sys.argv[sys.argv.index('--')+1]))
